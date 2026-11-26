from contextlib import ExitStack
from pathlib import Path

from PIL import Image


class Screenshot:
    def __init__(self, name, folder, extension="png"):
        self.folder = folder
        self.name = name if "." in name else f"{name}.{extension}"
        self.path = str(Path(folder) / self.name)
        self.name_for_gif = f"gif_with_diff_for_{self.name.split('.')[0]}.gif"

    @staticmethod
    def create_gif(gif_name, initial_screenshots, path, gif_duration_in_ms=200):
        with ExitStack() as stack:
            images = [
                stack.enter_context(Image.open(item.path))
                for item in initial_screenshots
            ]
            images[0].save(
                Path(path) / gif_name,
                format="GIF",
                save_all=True,
                append_images=images[1:],
                duration=gif_duration_in_ms,
                loop=0,
            )
