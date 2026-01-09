import getpass
import logging
import os
import pathlib
import requests

from jupyterhub.services.auth import HubOAuthCallbackHandler
from jupyterhub.services.auth import HubOAuth
from jupyterhub.utils import random_port, url_path_join
from traitlets import default

try:
    from jupyterlab.labhubapp import SingleUserLabApp
except ImportError:
    raise ImportError("You must have jupyterlab installed for this to work")

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class YarnSingleUserLabApp(SingleUserLabApp):
    @default('port')
    def _port(self):
        return random_port()

    def start(self):
        self.oauth_callback_handler_class = HubOAuthCallbackHandler

        # Initialize HubOAuth and configure OAuth
        hub_auth = HubOAuth()

        # Ensure OAuth configuration is correct
        logger.debug("OAuth API URL: %s", hub_auth.api_url)
        logger.debug("OAuth API Token: %s", hub_auth.api_token)

        url = url_path_join(hub_auth.api_url, "yarnspawner")
        headers = {"Authorization": f"token {hub_auth.api_token}"}

        # Add logging for request details
        logger.debug("Sending POST request to %s with headers %s and data %s", url, headers, {"port": self.port})

        try:
            response = requests.post(url, headers=headers, json={"port": self.port})
            response.raise_for_status()  # Will raise an exception for HTTP errors
        except requests.exceptions.RequestException as e:
            logger.error("Request failed: %s", e)
            raise

        logger.debug("Response status code: %d", response.status_code)
        logger.debug("Response text: %s", response.text)

        # Call the parent start method
        super().start()


def main(argv=None):
    # Set configuration directory to the user's home directory
    home = pathlib.Path.home()
    config_dir = home / ".jupyter"
    runtime_dir = config_dir / "runtime"

    user = getpass.getuser()

    if not config_dir.exists():
        config_dir.mkdir(exist_ok=True)

    if not runtime_dir.exists():
        runtime_dir.mkdir(exist_ok=True)

    os.environ['JUPYTER_RUNTIME_DIR'] = str(runtime_dir)
    os.environ['JUPYTER_DATA_DIR'] = str(config_dir)

    os.environ["JUPYTERHUB_OAUTH_ACCESS_SCOPES"] = f'["access:servers!server={user}/", "access:servers!user={user}"]'

    logger.debug("Environment variables set: JUPYTER_RUNTIME_DIR=%s, JUPYTER_DATA_DIR=%s, JUPYTERHUB_OAUTH_ACCESS_SCOPES=%s",
                 runtime_dir, config_dir, os.environ["JUPYTERHUB_OAUTH_ACCESS_SCOPES"])

    return YarnSingleUserLabApp.launch_instance(argv)


if __name__ == "__main__":
    main()
