"""Production settings, sized for a small free-tier instance."""
workers = 1          # one process keeps memory low; threads handle concurrency
threads = 4
timeout = 30
preload_app = True   # import the app once, before serving
accesslog = "-"
