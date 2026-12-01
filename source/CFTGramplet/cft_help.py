# Contextual Family Trees (CFT) - Gramps addon
# Copyright (C) 2019-2026  José Luís Cabral de Moura Borges
# SPDX-License-Identifier: GPL-2.0-or-later
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; see the LICENSE file.

"""Load local Help Markdown and render its basic formatting as GTK label markup."""
from pathlib import Path
import re
from html import escape


_INLINE = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)|\*\*([^*]+)\*\*|\*([^*]+)\*|`([^`]+)`")


def load_help(directory, languages):
    """Use Gramps' message language order, with English as the final fallback."""
    directory = Path(directory)
    if isinstance(languages, str):
        languages = languages.split(":")
    for language in languages or ():
        code = language.split(".", 1)[0].split("@", 1)[0].replace("-", "_")
        if not re.fullmatch(r"[A-Za-z]{2,3}(?:_[A-Za-z0-9]+)*", code):
            continue
        parts = code.split("_")
        code = "_".join([parts[0].lower()] + [p.upper() for p in parts[1:]])
        if parts[0].lower() == "en":
            break
        for candidate in dict.fromkeys((code, code.split("_")[0])):
            path = directory / ("Help-" + candidate + ".md")
            if path.is_file():
                return path.read_text(encoding="utf-8")
    return (directory / "Help.md").read_text(encoding="utf-8")


def inline_markup(text):
    """Translate the supported inline Markdown subset; escape all literal text."""
    result = []
    last = 0
    for match in _INLINE.finditer(text):
        result.append(escape(text[last:match.start()]))
        title, url, bold, italic, code = match.groups()
        if url is not None:
            result.append('<a href="{}">{}</a>'.format(escape(url), escape(title)))
        elif bold is not None:
            result.append('<b>' + escape(bold) + '</b>')
        elif italic is not None:
            result.append('<i>' + escape(italic) + '</i>')
        else:
            result.append('<tt>' + escape(code) + '</tt>')
        last = match.end()
    result.append(escape(text[last:]))
    return ''.join(result)


def help_blocks(markdown):
    """Yield headings, paragraphs and bullet items for the compact Help dialog.

    Repository navigation and screenshots remain available in the Markdown files;
    they are intentionally omitted from the in-application text-only dialog.
    """
    paragraph = []
    for line in markdown.splitlines() + [""]:
        line = line.strip()
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        bullet = re.match(r"^[-*+]\s+(.+)$", line)
        web_only = line.startswith("![") or bool(re.match(r"^\[[^\]]+\]\([^)]*\.md\)", line))
        if not line or heading or bullet or web_only:
            if paragraph:
                yield inline_markup(" ".join(paragraph))
                paragraph = []
        if not line or web_only:
            continue
        if heading:
            content = inline_markup(heading.group(2))
            if len(heading.group(1)) == 1:
                yield '<span size="large" weight="bold">' + content + '</span>'
            else:
                yield '<b>' + content + '</b>'
        elif bullet:
            yield '• ' + inline_markup(bullet.group(1))
        else:
            paragraph.append(line)
