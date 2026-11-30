"""Use the operating system's certificate store, so corporate TLS inspection proxies work.
Verification stays ON. This only adds the OS-trusted roots."""
try:
    import truststore

    truststore.inject_into_ssl()
except ImportError:  # falls back to certifi
    pass
