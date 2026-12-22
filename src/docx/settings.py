"""Settings object, providing access to document-level settings."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from docx.shared import ElementProxy

if TYPE_CHECKING:
    import docx.types as t
    from docx.oxml.settings import CT_Settings
    from docx.oxml.xmlchemy import BaseOxmlElement


class Settings(ElementProxy):
    """Provides access to document-level settings for a document.

    Accessed using the :attr:`.Document.settings` property.
    """

    def __init__(self, element: BaseOxmlElement, parent: t.ProvidesXmlPart | None = None):
        super().__init__(element, parent)
        self._settings = cast("CT_Settings", element)

    @property
    def protection(self) -> Protection:
        """A |Protection| object providing access to the document's editing restriction."""
        return Protection(self._settings, self._parent)

    @property
    def odd_and_even_pages_header_footer(self) -> bool:
        """True if this document has distinct odd and even page headers and footers.

        Read/write.
        """
        return self._settings.evenAndOddHeaders_val

    @odd_and_even_pages_header_footer.setter
    def odd_and_even_pages_header_footer(self, value: bool):
        self._settings.evenAndOddHeaders_val = value


class Protection(ElementProxy):
    """Provides access to the document's editing restriction.

    Accessed using the :attr:`.Document.protection` property.
    """

    def __init__(self, element: BaseOxmlElement, parent: t.ProvidesXmlPart | None = None):
        super().__init__(element, parent)
        self._settings = cast("CT_Settings", element)

    @property
    def read_only(self) -> bool:
        """True when the document is restricted to read-only editing and enforced.

        Read/write. Assigning |True| writes ``w:documentProtection`` with
        ``w:edit="readOnly"`` and ``w:enforcement="1"``; assigning |False| removes it.
        """
        protection = self._settings.documentProtection
        return bool(
            protection is not None
            and protection.edit == "readOnly"
            and protection.enforcement
        )

    @read_only.setter
    def read_only(self, value: bool):
        if not value:
            self._settings._remove_documentProtection()
            return
        protection = self._settings.get_or_add_documentProtection()
        protection.edit = "readOnly"
        protection.enforcement = True
