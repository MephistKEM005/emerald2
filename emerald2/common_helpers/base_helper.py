def get_value(data, path):
    if not path.startswith("/"):
        raise AssertionError(f"Expected a slash path, got {path!r}")
    current = data
    visited = ""
    for key in path[1:].split("/"):
        visited += "/" + key
        try:
            if isinstance(current, dict):
                current = current[key]
            elif isinstance(current, list) and key.isascii() and key.isdecimal():
                current = current[int(key)]
            else:
                raise KeyError(key)
        except (KeyError, IndexError) as error:
            raise AssertionError(f"No value at {visited!r}") from error
    return current
