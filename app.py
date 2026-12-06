"""Single-process entry point for the four Jigongshan Flask modules."""
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template
from werkzeug.middleware.dispatcher import DispatcherMiddleware

load_dotenv(Path(__file__).with_name(".env"))

from modules import consumption, crowd, guide, video  # noqa: E402

app = Flask(__name__)


@app.get("/")
def home():
    return render_template("portal.html")


app.wsgi_app = DispatcherMiddleware(app.wsgi_app, {
    "/consumption": consumption.app,
    "/crowd": crowd.app,
    "/guide": guide.app,
    "/video": video.app,
})


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5100")), debug=False)
