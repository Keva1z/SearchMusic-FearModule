from fearModule import FearClient, Module

from .handlers import search


class SearchMusic(Module):
    name: str = "Search Music"
    version: str = "1.0.3"
    author: str = "Keva1z"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        self.add_commands([search.command])

    def on_unload(self) -> None:
        pass
