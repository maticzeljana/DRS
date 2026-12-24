#from backend.bootstrap import create_app
#from backend.bootstrap.extensions import socketio

#app = create_app()

#if __name__ == "__main__":
#    socketio.run(app, host="0.0.0.0", port=5000, debug=True)

import os
import logging
from multiprocessing import freeze_support

from backend.bootstrap import create_app
from backend.bootstrap.extensions import socketio


def main():
    logging.basicConfig(level=logging.INFO)

    app = create_app()

    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        use_reloader=False,
    )


if __name__ == "__main__":
    freeze_support()
    main()