## Cache Object :

- A Dict having Key:Value Pair


## SimpleTTLCache Class

Creates an object having attributes TTL(time to live) and Dict for storing Key:Value Pair.

- Get(key):
- put(key,value):
- delete(key):
- cleanUp():

### Get(key, default) Method:

- Checks the dict for key, if found result value
- Else return default
- if found key & expiry time < current time, delete it and return default

### put(key,value) Method:

- Checks the dict for key
- if found key, returns
- else adds key, value & expiry time

### delete(key) Method:

- Checks the dict for key
- if found key, delete it and returns
- else returns None

### cleanUp() Method:

- Checks the dict for expired keys and delete them


## TTLCache Class (`app/local_cache.py`)

A bigger, safer version of `SimpleTTLCache` for real apps.
Stores `(value, expires_at)` inside an `OrderedDict`.

### OrderedDict & maxsize (LRU Eviction)
- **Why:** If you have too many keys, a normal dict grows forever and uses up memory.
- **How:** `move_to_end(key)` puts recently used keys at the back. When cache is full (`len > maxsize`), `popitem(last=False)` removes the oldest used key from the front.

### Per-key TTL
- **Why:** Some values should expire faster than others (like missing products).
- **How:** `set(key, value, ttl=None)` uses the custom `ttl` if given, otherwise uses default `self._ttl`.

### Threading Lock
- **Why:** If two threads read/write at the same time, they can mess up the data or counters.
- **How:** Every method (`get`, `set`, `invalidate`, `clear`, `stats`) runs inside `with self._lock:`.

### Clock Parameter
- **Why:** Makes testing expiry easy without waiting with `sleep()`, and avoids wall-clock jumps.
- **How:** Uses `time.monotonic` by default, or a fake clock function during tests.

### get(key, default) Method:
- Checks if key exists; if not, adds 1 to `misses` and returns `default`
- If expired, deletes key, adds 1 to `misses`, and returns `default`
- If valid, moves key to the back, adds 1 to `hits`, and returns `value`

### set(key, value, ttl) Method:
- Deletes all expired keys first
- Saves `(value, now + lifetime)` and moves key to the back
- If size is more than `maxsize`, removes the front (least recently used) key and adds 1 to `evictions`

### invalidate(key) / clear() / stats() Methods:
- `invalidate(key)`: removes a single key if it exists
- `clear()`: empties the whole cache
- `stats()`: returns `hits`, `misses`, `evictions`, and `hit_ratio`


## ProductRepository Class (`app/repository.py`)

A fake database kept in memory.

- **Why:** Lets us test caching and measure speed without a real database.
- **How:**
  - `Product` is a `frozen=True` dataclass so callers can't accidentally change cached data.
  - `get(product_id)`: calls `sleep(delay)` to act like a slow DB and increases `read_count` safely with a lock.
  - `update_price(product_id, price)`: saves a new copy using `replace()` instead of editing the old object.
  - `create(product)`: adds a new product, or raises an error if the ID already exists.


## ProductService Class (`app/product_service.py`)

Sits in front of the cache and the DB. Handles all caching rules so the rest of the app stays simple.

### MISSING Sentinel (`MISSING = object()`)
- **Why:** `None` is a real result when a product doesn't exist. Checking `if result is None` would look like a cache miss every time.
- **How:** `cache.get(key, MISSING)` lets us tell the difference between "not in cache" (`MISSING`) and "cached as not found" (`None`).

### Negative Caching (`negative_ttl = 5`)
- **Why:** If people keep asking for a product ID that doesn't exist, every request would hit the DB.
- **How:** When DB returns `None`, we still cache `None`, but with a short TTL (5s instead of 60s).

### Versioned Keys (`product:v1:{product_id}`)
- **Why:** If we change what a `Product` looks like later, old cached data won't break the new code.
- **How:** Change `v1` to `v2` so new code ignores old entries until they expire.

### TTL Jitter (`ttl - randint(0, jitter)`)
- **Why:** If many keys are saved at the same time with the exact same TTL, they all expire together and hit the DB at once.
- **How:** Randomly subtract 0 to 15 seconds so keys expire at slightly different times.

### Lock Pool (64 Locks)
- **Why:** One big lock slows down unrelated products. Making one lock per product ID uses unlimited memory.
- **How:** Keep 64 locks in a list and pick one using `hash(key) % 64`.

### Request Coalescing (Double-Checked Locking)
- **Why:** If 20 users ask for the same uncached product at the exact same time, we don't want 20 DB queries (cache stampede).
- **How:**
  1. Check cache first (fast, no lock)
  2. On miss, grab the lock for that key
  3. Check cache **again** (another thread might have already filled it while we waited)
  4. Only if still missing, read from DB and save to cache

### DB-First Invalidation (`update_price` & `create_product`)
- **Why:** The database is the source of truth. If the DB update fails, we shouldn't mess with the cache.
- **How:** Inside the lock, update/create in DB first, then call `cache.invalidate(key)` so the next read fetches fresh data (and clears any old `None` entry).


## Concurrent Benchmark (`benchmark_concurrent.py`)

Tests what happens when 20 threads ask for `product:1` at the exact same moment on an empty cache.

- **Why:** Shows why request coalescing matters under traffic.
- **How:** Uses `Barrier(20)` so all 20 threads start together.
  - `Coalescing: False`: all 20 miss at once -> **20 DB queries**
  - `Coalescing: True`: 1 thread queries DB and fills cache, the other 19 wait and reuse it -> **1 DB query**


## Step-by-Step Implementation

How to build everything in order from scratch:

### Step 1: Start with a basic TTL cache (`simple_cache.py`)
1. Create a class with `ttl` and a plain dict `self._data = {}`.
2. In `set(key, value)`, store `(value, monotonic() + ttl)`.
3. In `get(key, default=None)`, check if key exists; if expired, delete it and return `default`; else return `value`.
4. Add `delete(key)` and `clear()`.

### Step 2: Upgrade to a safe cache (`app/local_cache.py`)
1. Switch `self._data` from `dict` to `OrderedDict` and add `maxsize`.
2. On `get()` hit and `set()`, call `move_to_end(key)`.
3. In `set()`, delete expired keys first; if `len > maxsize`, call `popitem(last=False)` and bump `evictions`.
4. Add optional `ttl=None` argument to `set()` for per-key expiry.
5. Add `clock=monotonic` to `__init__` for easy testing.
6. Wrap every method in `with self._lock:` for thread safety.
7. Add `hits`, `misses`, `evictions`, `invalidate(key)`, and `stats()`.

### Step 3: Build a fake database (`app/repository.py`)
1. Create a frozen `Product` dataclass (`id`, `name`, `price`).
2. Create `ProductRepository` with a dict of sample products, `delay`, `read_count`, and a `Lock`.
3. In `get(product_id)`, `sleep(delay)`, then under the lock bump `read_count` and return the product.
4. Add `update_price(product_id, price)` using `replace()` and `create(product)` checking for duplicate IDs.

### Step 4: Add Cache-Aside & safeguards (`app/product_service.py`)
1. Define `MISSING = object()` to tell apart "not in cache" vs cached `None`.
2. Create `ProductService(repository, cache, ttl=60, negative_ttl=5, jitter=15)` and validate `jitter` and `negative_ttl`.
3. Add a fixed pool of 64 locks (`self._locks`) and `_lock_for(key)` using `hash(key) % 64`.
4. Add `_key(product_id)` returning `f"product:v1:{product_id}"`.
5. Add `_positive_ttl()` returning `ttl - random.randint(0, jitter)`.
6. In `get_product(product_id)`:
   - Check cache with `MISSING`; return immediately on hit.
   - Acquire `_lock_for(key)` and check cache **again** (double-checked locking).
   - On miss, call `repository.get(product_id)`.
   - Use `negative_ttl` if result is `None`, else `_positive_ttl()`.
   - Save to cache with `cache.set(key, result, ttl=lifetime)` and return.
7. In `update_price(product_id, price)` and `create_product(product)`:
   - Acquire `_lock_for(key)`.
   - Update/create in DB first.
   - Call `cache.invalidate(key)` and return.

### Step 5: Test concurrency (`benchmark_concurrent.py`)
1. Create `ProductRepository(delay=0.1)`, `TTLCache()`, `ProductService(repository, cache)`.
2. Create `Barrier(20)` so 20 threads hit the empty cache at the exact same time.
3. Run once directly against `cache` + `repository` (`coalescing=False`) -> expect 20 DB queries.
4. Run once through `service.get_product(1)` (`coalescing=True`) -> expect 1 DB query.
