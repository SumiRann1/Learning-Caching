Both benchmarks gave nearly identical results (~5.01 s → ~0.05 s) because the benchmark only tested the **happy path**:

- **1 key** (`product:101`) — never fills the cache
- **1 thread** — no concurrent reads/writes
- **No expiration** — finishes in ~50 ms, well under the 60 s TTL

In a real app, the differences between [SimpleTTLCache](file:///home/sumirann/Documents/Winter%202k26/Caching/simple_cache.py) and [TTLCache](file:///home/sumirann/Documents/Winter%202k26/Caching/local_cache.py) show up in edge cases:

| Scenario | `SimpleTTLCache` | `TTLCache` |
|---|---|---|
| **Millions of unique keys** (e.g., user IDs) | Keeps growing forever (risk of running out of memory) | Caps size at `maxsize` and evicts the **least recently used** key via `OrderedDict` |
| **Expired keys never read again** | Stay in memory forever | Cleaned up on every `set()` call |
| **Multiple threads / web server** | Race conditions can corrupt counts/state or cause inconsistent reads/writes | Protected by `threading.Lock` |
| **Monitoring / debugging** | No built-in metrics | Tracks `hits`, `misses`, `evictions`, and `hit_ratio` via `stats()` |
| **Unit testing TTL expiry** | Have to call `sleep()` in tests | Can pass a fake `clock` to jump forward in time instantly |

**Rule of thumb:**
- Use `SimpleTTLCache` for small, single-threaded scripts with a limited number of keys.
- Use `TTLCache` when you have unbounded keys, multiple threads, or need visibility into how well the cache is performing.