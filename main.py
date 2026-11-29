"""Start the assistant from a source checkout: ``python main.py``.

After ``pip install .`` the same app starts with the ``perry`` command
from any folder.
"""

from assistant.app import main

if __name__ == "__main__":
    main()
