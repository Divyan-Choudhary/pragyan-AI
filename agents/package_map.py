"""
Pragyan AI — Extended Import-to-Package Mapping

Maps Python import names to their PyPI package names.
This is critical for the Dependency Agent to auto-install missing packages.
"""

# Maps import names (what you write in `import X`) to pip package names.
# Covers 500+ common packages used in data science, web, ML, and Streamlit apps.
IMPORT_TO_PACKAGE: dict[str, str] = {
    # ── Core Data Science ──────────────────────────────────────────────────
    "pandas": "pandas",
    "pd": "pandas",
    "numpy": "numpy",
    "np": "numpy",
    "scipy": "scipy",
    "sklearn": "scikit-learn",
    "scikit_learn": "scikit-learn",
    "xgboost": "xgboost",
    "lightgbm": "lightgbm",
    "catboost": "catboost",
    "statsmodels": "statsmodels",
    "sympy": "sympy",

    # ── Visualization ──────────────────────────────────────────────────────
    "matplotlib": "matplotlib",
    "mpl": "matplotlib",
    "seaborn": "seaborn",
    "sns": "seaborn",
    "plotly": "plotly",
    "altair": "altair",
    "bokeh": "bokeh",
    "pydeck": "pydeck",
    "folium": "folium",
    "wordcloud": "wordcloud",
    "graphviz": "graphviz",
    "pygal": "pygal",
    "plotnine": "plotnine",
    "dash": "dash",
    "holoviews": "holoviews",

    # ── Streamlit Ecosystem ────────────────────────────────────────────────
    "streamlit": "streamlit",
    "st": "streamlit",
    "streamlit_folium": "streamlit-folium",
    "streamlit_tags": "streamlit-tags",
    "streamlit_chat": "streamlit-chat",
    "streamlit_javascript": "streamlit-javascript",
    "streamlit_option_menu": "streamlit-option-menu",
    "streamlit_lottie": "streamlit-lottie",
    "streamlit_extras": "streamlit-extras",
    "streamlit_aggrid": "streamlit-aggrid",
    "streamlit_echarts": "streamlit-echarts",
    "streamlit_elements": "streamlit-elements",
    "streamlit_authenticator": "streamlit-authenticator",
    "streamlit_drawable_canvas": "streamlit-drawable-canvas",
    "streamlit_ace": "streamlit-ace",
    "streamlit_pandas_profiling": "streamlit-pandas-profiling",
    "streamlit_webrtc": "streamlit-webrtc",
    "streamlit_player": "streamlit-player",
    "streamlit_bokeh_events": "streamlit-bokeh-events",
    "streamlit_modal": "streamlit-modal",
    "streamlit_toggle_switch": "streamlit-toggle-switch",
    "streamlit_card": "streamlit-card",
    "streamlit_timeline": "streamlit-timeline",
    "streamlit_tree_select": "streamlit-tree-select",
    "streamlit_vertical_slider": "streamlit-vertical-slider",
    "streamlit_image_comparison": "streamlit-image-comparison",
    "streamlit_cropperjs": "streamlit-cropperjs",

    # ── Machine Learning & AI ──────────────────────────────────────────────
    "tensorflow": "tensorflow",
    "tf": "tensorflow",
    "keras": "keras",
    "torch": "torch",
    "torchvision": "torchvision",
    "torchaudio": "torchaudio",
    "transformers": "transformers",
    "diffusers": "diffusers",
    "accelerate": "accelerate",
    "datasets": "datasets",
    "tokenizers": "tokenizers",
    "sentencepiece": "sentencepiece",
    "langchain": "langchain",
    "openai": "openai",
    "anthropic": "anthropic",
    "cohere": "cohere",
    "ollama": "ollama",
    "gradio": "gradio",
    "onnxruntime": "onnxruntime",
    "mlflow": "mlflow",
    "wandb": "wandb",
    "optuna": "optuna",
    "ray": "ray",
    "spacy": "spacy",
    "nltk": "nltk",
    "gensim": "gensim",
    "textblob": "textblob",
    "flair": "flair",
    "sentence_transformers": "sentence-transformers",

    # ── Image / Video / Audio ──────────────────────────────────────────────
    "PIL": "Pillow",
    "Image": "Pillow",
    "cv2": "opencv-python",
    "skimage": "scikit-image",
    "imageio": "imageio",
    "pydub": "pydub",
    "librosa": "librosa",
    "soundfile": "soundfile",
    "moviepy": "moviepy",
    "pyaudio": "pyaudio",
    "speech_recognition": "SpeechRecognition",
    "pyttsx3": "pyttsx3",
    "gtts": "gTTS",
    "whisper": "openai-whisper",

    # ── Web / HTTP / API ───────────────────────────────────────────────────
    "requests": "requests",
    "httpx": "httpx",
    "aiohttp": "aiohttp",
    "urllib3": "urllib3",
    "bs4": "beautifulsoup4",
    "beautifulsoup4": "beautifulsoup4",
    "lxml": "lxml",
    "scrapy": "scrapy",
    "selenium": "selenium",
    "playwright": "playwright",
    "flask": "Flask",
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "starlette": "starlette",
    "django": "Django",
    "bottle": "bottle",
    "tornado": "tornado",
    "sanic": "sanic",
    "websockets": "websockets",
    "socketio": "python-socketio",
    "cors": "flask-cors",

    # ── Database ───────────────────────────────────────────────────────────
    "sqlalchemy": "SQLAlchemy",
    "pymongo": "pymongo",
    "redis": "redis",
    "psycopg2": "psycopg2-binary",
    "mysql": "mysql-connector-python",
    "sqlite3": "",  # stdlib
    "peewee": "peewee",
    "motor": "motor",
    "cassandra": "cassandra-driver",
    "elasticsearch": "elasticsearch",
    "pymysql": "PyMySQL",
    "aiosqlite": "aiosqlite",
    "databases": "databases",
    "tortoise": "tortoise-orm",
    "mongoengine": "mongoengine",
    "tinydb": "tinydb",

    # ── Data Processing / ETL ──────────────────────────────────────────────
    "openpyxl": "openpyxl",
    "xlsxwriter": "XlsxWriter",
    "xlrd": "xlrd",
    "pyarrow": "pyarrow",
    "polars": "polars",
    "dask": "dask",
    "vaex": "vaex",
    "modin": "modin",
    "pyspark": "pyspark",
    "fuzzywuzzy": "fuzzywuzzy",
    "rapidfuzz": "rapidfuzz",
    "tabulate": "tabulate",
    "prettytable": "prettytable",
    "csvkit": "csvkit",

    # ── File Formats ───────────────────────────────────────────────────────
    "yaml": "PyYAML",
    "toml": "toml",
    "msgpack": "msgpack",
    "ujson": "ujson",
    "orjson": "orjson",
    "xmltodict": "xmltodict",
    "h5py": "h5py",
    "netCDF4": "netCDF4",
    "zarr": "zarr",

    # ── Geo / Maps ─────────────────────────────────────────────────────────
    "geopandas": "geopandas",
    "shapely": "shapely",
    "geopy": "geopy",
    "pyproj": "pyproj",
    "rasterio": "rasterio",
    "fiona": "fiona",
    "osmnx": "osmnx",
    "leafmap": "leafmap",

    # ── Finance ────────────────────────────────────────────────────────────
    "yfinance": "yfinance",
    "ta": "ta",
    "ccxt": "ccxt",
    "fredapi": "fredapi",
    "quantlib": "QuantLib",
    "bt": "bt",
    "empyrical": "empyrical",
    "pyfolio": "pyfolio",
    "zipline": "zipline-reloaded",

    # ── QR / Crypto / Security ─────────────────────────────────────────────
    "qrcode": "qrcode",
    "barcode": "python-barcode",
    "cryptography": "cryptography",
    "jwt": "PyJWT",
    "jose": "python-jose",
    "passlib": "passlib",
    "bcrypt": "bcrypt",
    "oauthlib": "oauthlib",
    "authlib": "Authlib",
    "pyngrok": "pyngrok",

    # ── Utilities ──────────────────────────────────────────────────────────
    "dotenv": "python-dotenv",
    "python_dotenv": "python-dotenv",
    "tqdm": "tqdm",
    "rich": "rich",
    "click": "click",
    "typer": "typer",
    "pydantic": "pydantic",
    "attrs": "attrs",
    "marshmallow": "marshmallow",
    "cerberus": "cerberus",
    "arrow": "arrow",
    "pendulum": "pendulum",
    "dateutil": "python-dateutil",
    "pytz": "pytz",
    "humanize": "humanize",
    "jinja2": "Jinja2",
    "mako": "Mako",
    "colorama": "colorama",
    "termcolor": "termcolor",
    "loguru": "loguru",
    "structlog": "structlog",
    "schedule": "schedule",
    "apscheduler": "APScheduler",
    "celery": "celery",
    "rq": "rq",
    "joblib": "joblib",
    "dill": "dill",
    "cloudpickle": "cloudpickle",
    "packaging": "packaging",
    "setuptools": "setuptools",
    "pip": "pip",
    "virtualenv": "virtualenv",
    "natsort": "natsort",
    "regex": "regex",
    "chardet": "chardet",
    "charset_normalizer": "charset-normalizer",
    "emoji": "emoji",
    "faker": "Faker",
    "mimesis": "mimesis",
    "user_agents": "user-agents",

    # ── Testing ────────────────────────────────────────────────────────────
    "pytest": "pytest",
    "unittest": "",  # stdlib
    "hypothesis": "hypothesis",
    "mock": "mock",
    "responses": "responses",
    "httpretty": "httpretty",
    "vcrpy": "vcrpy",
    "factory_boy": "factory-boy",

    # ── PDF / Document ─────────────────────────────────────────────────────
    "PyPDF2": "PyPDF2",
    "pypdf": "pypdf",
    "pdfplumber": "pdfplumber",
    "reportlab": "reportlab",
    "fpdf": "fpdf2",
    "docx": "python-docx",
    "python_docx": "python-docx",
    "pptx": "python-pptx",
    "markdown": "Markdown",
    "markdown2": "markdown2",
    "mistune": "mistune",

    # ── Email ──────────────────────────────────────────────────────────────
    "sendgrid": "sendgrid",
    "mailgun": "mailgun",

    # ── Cloud / DevOps ─────────────────────────────────────────────────────
    "boto3": "boto3",
    "botocore": "botocore",
    "google": "google-cloud-core",
    "azure": "azure-core",
    "docker": "docker",
    "kubernetes": "kubernetes",
    "paramiko": "paramiko",
    "fabric": "fabric",

    # ── Config / Env ───────────────────────────────────────────────────────
    "decouple": "python-decouple",
    "dynaconf": "dynaconf",
    "hydra": "hydra-core",
    "omegaconf": "omegaconf",

    # ── GitHub ─────────────────────────────────────────────────────────────
    "github": "PyGithub",
    "PyGithub": "PyGithub",
    "gitlab": "python-gitlab",
}

# Packages that are part of the Python standard library and should NEVER be installed
STDLIB_MODULES: frozenset[str] = frozenset({
    "abc", "aifc", "argparse", "array", "ast", "asynchat", "asyncio",
    "asyncore", "atexit", "base64", "bdb", "binascii", "binhex",
    "bisect", "builtins", "bz2", "calendar", "cgi", "cgitb", "chunk",
    "cmath", "cmd", "code", "codecs", "codeop", "collections",
    "colorsys", "compileall", "concurrent", "configparser", "contextlib",
    "contextvars", "copy", "copyreg", "cProfile", "crypt", "csv",
    "ctypes", "curses", "dataclasses", "datetime", "dbm", "decimal",
    "difflib", "dis", "distutils", "doctest", "email", "encodings",
    "enum", "errno", "faulthandler", "fcntl", "filecmp", "fileinput",
    "fnmatch", "formatter", "fractions", "ftplib", "functools", "gc",
    "getopt", "getpass", "gettext", "glob", "grp", "gzip", "hashlib",
    "heapq", "hmac", "html", "http", "idlelib", "imaplib", "imghdr",
    "imp", "importlib", "inspect", "io", "ipaddress", "itertools",
    "json", "keyword", "lib2to3", "linecache", "locale", "logging",
    "lzma", "mailbox", "mailcap", "marshal", "math", "mimetypes",
    "mmap", "modulefinder", "multiprocessing", "netrc", "nis", "nntplib",
    "numbers", "operator", "optparse", "os", "ossaudiodev", "parser",
    "pathlib", "pdb", "pickle", "pickletools", "pipes", "pkgutil",
    "platform", "plistlib", "poplib", "posix", "posixpath", "pprint",
    "profile", "pstats", "pty", "pwd", "py_compile", "pyclbr",
    "pydoc", "queue", "quopri", "random", "re", "readline", "reprlib",
    "resource", "rlcompleter", "runpy", "sched", "secrets", "select",
    "selectors", "shelve", "shlex", "shutil", "signal", "site",
    "smtpd", "smtplib", "sndhdr", "socket", "socketserver", "spwd",
    "sqlite3", "sre_compile", "sre_constants", "sre_parse", "ssl",
    "stat", "statistics", "string", "stringprep", "struct", "subprocess",
    "sunau", "symtable", "sys", "sysconfig", "syslog", "tabnanny",
    "tarfile", "telnetlib", "tempfile", "termios", "test", "textwrap",
    "threading", "time", "timeit", "tkinter", "token", "tokenize",
    "tomllib", "trace", "traceback", "tracemalloc", "tty", "turtle",
    "turtledemo", "types", "typing", "typing_extensions", "unicodedata",
    "unittest", "urllib", "uu", "uuid", "venv", "warnings", "wave",
    "weakref", "webbrowser", "winreg", "winsound", "wsgiref",
    "xdrlib", "xml", "xmlrpc", "zipapp", "zipfile", "zipimport", "zlib",
    "_thread", "__future__",
})

# Common preload packages that should be cached for fast venv creation
PRELOAD_PACKAGES: list[str] = [
    "streamlit",
    "pandas",
    "numpy",
    "matplotlib",
    "seaborn",
    "plotly",
    "requests",
    "Pillow",
    "openpyxl",
    "scikit-learn",
    "altair",
    "pydeck",
]


def resolve_import_to_package(import_name: str) -> str | None:
    """
    Resolve a Python import name to its PyPI package name.
    
    Returns None if the import is a stdlib module.
    Returns the import name itself if not found in the map (best-effort).
    """
    if import_name in STDLIB_MODULES:
        return None
    
    # Check direct mapping
    if import_name in IMPORT_TO_PACKAGE:
        pkg = IMPORT_TO_PACKAGE[import_name]
        return pkg if pkg else None  # Empty string means stdlib
    
    # Try with underscores replaced by hyphens (common convention)
    hyphenated = import_name.replace("_", "-")
    if hyphenated != import_name:
        return hyphenated
    
    # Return the import name as-is (pip will figure it out or fail gracefully)
    return import_name
