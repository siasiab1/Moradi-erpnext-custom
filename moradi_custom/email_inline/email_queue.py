from __future__ import annotations

import re
from email import policy
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.parser import Parser
from typing import TYPE_CHECKING

import frappe
from frappe.email.email_body import (
    add_attachment,
    get_filecontent_from_path,
    replace_filename_with_cid,
)

if TYPE_CHECKING:
    from email.message import Message


MORADI_EMAIL_ACCOUNT = "Moradi Gmail"
MORADI_REFERENCE_DOCTYPE = "Sales Invoice"
MORADI_LOGO_PATH = "files/MoradiFoodLogo.png"
MORADI_LOGO_FILENAME = "MoradiFoodLogo.png"

LOGO_HTML = (
    f'<div data-moradi-inline-logo="true" style="margin-top:24px;">'
    f'<img embed="{MORADI_LOGO_PATH}" alt="Moradi Food" width="180" '
    'style="display:block; max-width:180px; height:auto; border:0;">'
    "</div>"
)


def is_moradi_sales_invoice_queue(queue) -> bool:
    return (
        queue.reference_doctype == MORADI_REFERENCE_DOCTYPE
        and queue.email_account == MORADI_EMAIL_ACCOUNT
    )


def ensure_moradi_logo_on_queue(queue, logo_content: bytes | None = None) -> bool:
    """Add the CID logo without changing the queue's document attachments."""
    if not is_moradi_sales_invoice_queue(queue) or not queue.message:
        return False

    logo_content = logo_content or get_filecontent_from_path(MORADI_LOGO_PATH)
    if not logo_content:
        return False

    message = Parser(policy=policy.SMTP.clone(refold_source="none")).parsestr(queue.message)
    html_parent, html_index, html_part = _find_html_part(message)
    if html_part is None:
        return False

    html = html_part.get_content()
    if _has_matching_inline_logo(message, html):
        return False

    html = _normalize_existing_logo_reference(html)
    if not _has_logo_embed(html):
        html = _append_logo_below_message(html)

    html, inline_images = replace_filename_with_cid(
        html,
        {
            MORADI_LOGO_PATH: logo_content,
            MORADI_LOGO_FILENAME: logo_content,
        },
    )
    if not inline_images:
        return False

    new_html_part = MIMEText(html, "html", "utf-8", policy=policy.SMTP)
    related = _related_parent_or_new(html_parent, html_index, new_html_part)

    for image in inline_images:
        add_attachment(
            image["filename"],
            image["filecontent"],
            content_id=image["content_id"],
            parent=related,
            inline=True,
        )

    queue.message = message.as_string(policy=policy.SMTP)
    return True


def _find_html_part(message: "Message"):
    for parent in message.walk():
        if not parent.is_multipart():
            continue
        for index, part in enumerate(parent.get_payload()):
            if part.get_content_type() == "text/html":
                return parent, index, part
    return None, None, None


def _has_matching_inline_logo(message: "Message", html: str) -> bool:
    for part in message.walk():
        if part.get_filename() != MORADI_LOGO_FILENAME:
            continue
        content_id = (part.get("Content-ID") or "").strip("<> \t\r\n")
        if content_id and f"cid:{content_id}" in html:
            return True
    return False


def _normalize_existing_logo_reference(html: str) -> str:
    """Turn an exact public logo URL into Frappe's native embed attribute."""
    pattern = re.compile(
        rf"\s+src=(?P<quote>['\"])(?:https?://[^'\"]+)?/?files/{re.escape(MORADI_LOGO_FILENAME)}(?P=quote)",
        flags=re.IGNORECASE,
    )
    return pattern.sub(f' embed="{MORADI_LOGO_PATH}"', html)


def _has_logo_embed(html: str) -> bool:
    return bool(
        re.search(
            rf"embed=['\"]/?{re.escape(MORADI_LOGO_PATH)}['\"]",
            html,
            flags=re.IGNORECASE,
        )
    )


def _append_logo_below_message(html: str) -> str:
    body_close = html.lower().rfind("</body>")
    if body_close >= 0:
        return f"{html[:body_close]}{LOGO_HTML}{html[body_close:]}"
    return f"{html}{LOGO_HTML}"


def _related_parent_or_new(html_parent, html_index: int, html_part):
    if html_parent.get_content_type() == "multipart/related":
        payload = html_parent.get_payload()
        payload[html_index] = html_part
        html_parent.set_payload(payload)
        return html_parent

    related = MIMEMultipart("related", policy=policy.SMTP)
    related.attach(html_part)
    payload = html_parent.get_payload()
    payload[html_index] = related
    html_parent.set_payload(payload)
    return related


class MoradiEmailQueueInlineLogoMixin:
    """Final-stage CID safeguard for Moradi Sales Invoice email queue records."""

    def before_insert(self):
        parent_before_insert = getattr(super(), "before_insert", None)
        if parent_before_insert:
            parent_before_insert()

        if not is_moradi_sales_invoice_queue(self):
            return

        try:
            ensure_moradi_logo_on_queue(self)
        except Exception:
            frappe.log_error(
                title="Unable to embed Moradi Sales Invoice email logo",
                message=frappe.get_traceback(),
                reference_doctype=self.reference_doctype,
                reference_name=self.reference_name,
            )
