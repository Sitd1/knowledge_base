from abc import ABC, abstractmethod


class BaseParser(ABC):
    """
    Base class for all document parsers.
    """

    @property
    @abstractmethod
    def supported_extensions(self) -> set[str]:
        """
        Returns a set of supported file extensions (e.g. {'.pdf', '.docx'}).
        """
        pass

    def supports(self, extension: str) -> bool:
        """
        Returns True if the parser supports the given file extension.
        """
        return extension.lower() in self.supported_extensions

    @abstractmethod
    def parse(self, file_path: str) -> str:
        """
        Parses the file and returns its content in Markdown format.
        """
        pass
