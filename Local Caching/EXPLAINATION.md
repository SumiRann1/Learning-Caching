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




  