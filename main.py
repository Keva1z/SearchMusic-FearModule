from typing import TYPE_CHECKING

from fearModule import FearClient, Module

if TYPE_CHECKING:
    from handlers import search

from .handlers import search  # ty: ignore[import-not-found]


class SearchMusic(Module):
    name: str = "Search Music"
    version: str = "1.0.4"
    author: str = "Keva1z"

    def __init__(self, client: FearClient) -> None:
        super().__init__(client)

    def on_load(self) -> None:
        self.add_commands([search.command])

    def on_unload(self) -> None:
        pass
