"""
Command Validator - Command legal checker

Validator receives a parsed Command and checks its validity.
Validator does NOT auto-guess, only validates.

Rules per CommandType:

    CREATE_SITE:
        - url required and must be valid
        - fields must not be empty

    DEBUG:
        - site_path or site_name required

    FULL_RUN:
        - site_path or site_name required

    CHANGE_KEYWORD:
        - site_path or site_name required
        - keyword required

    REANALYZE:
        - site_path or site_name required

    REBUILD:
        - site_path or site_name required

    EXPORT:
        - site_path or site_name required
        - output_format must be a supported format
"""

from __future__ import annotations

from dataclasses import dataclass, field

from command.models import Command, CommandType, CommandStatus
from command.schema import validate_url, validate_output_format, validate_fields


@dataclass
class ValidationError:
    """A single validation error"""
    field: str
    message: str


@dataclass
class ValidationResult:
    """Validation result with errors and warnings"""
    is_valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add_error(self, field: str, message: str) -> None:
        self.errors.append(ValidationError(field=field, message=message))
        self.is_valid = False

    def add_warning(self, message: str) -> None:
        self.warnings.append(message)

    def __bool__(self) -> bool:
        return self.is_valid


_REQUIRED_RULES: dict[CommandType, list[str]] = {
    CommandType.CREATE_SITE: ["url", "fields"],
    CommandType.DEBUG: ["site_identifier"],
    CommandType.FULL_RUN: ["site_identifier"],
    CommandType.CHANGE_KEYWORD: ["site_identifier", "keyword"],
    CommandType.REANALYZE: ["site_identifier"],
    CommandType.REBUILD: ["site_identifier"],
    CommandType.EXPORT: ["site_identifier", "output_format"],
}


def _has_site_identifier(params) -> bool:
    return bool(params.site_path or params.site_name)


def validate(command: Command) -> ValidationResult:
    """Validate a Command's legality.

    Args:
        command: The Command to validate

    Returns:
        ValidationResult with is_valid flag and errors list
    """
    result = ValidationResult(is_valid=True)

    if not isinstance(command, Command):
        result.add_error("command", "Parameter must be a Command type")
        return result

    cmd_type = command.type
    params = command.params

    # Validate CommandType
    if isinstance(cmd_type, CommandType):
        type_value = cmd_type.value
    else:
        type_value = str(cmd_type)

    if not CommandType.has_value(type_value):
        result.add_error("type", "Unsupported Command type: " + type_value)
        return result

    # Check required params per type
    rules = _REQUIRED_RULES.get(cmd_type, [])

    for rule in rules:
        if rule == "url":
            if not params.url:
                result.add_error("url", "URL is required. Usage: new_site name https://example.com fields: ...")
            elif not params.url.startswith(("http://", "https://")):
                result.add_error("url", "URL must start with http:// or https://, got: " + (params.url[:30] or ""))
            else:
                url_valid, url_msg = validate_url(params.url)
                if not url_valid:
                    result.add_error("url", url_msg)

        elif rule == "fields":
            if not params.fields:
                result.add_error("fields", "Fields list is required. Usage: new_site ... fields: title, price")
            else:
                fields_valid, fields_msg = validate_fields(params.fields)
                if not fields_valid:
                    result.add_error("fields", fields_msg)

        elif rule == "site_identifier":
            if not _has_site_identifier(params):
                result.add_error("site", "Site name is required. Please provide a site name.")

        elif rule == "keyword":
            if not params.keyword or not params.keyword.strip():
                result.add_error("keyword", "Keyword is required. Usage: site_name change_keyword: new_keyword")

        elif rule == "output_format":
            if params.output_format:
                fmt_valid, fmt_msg = validate_output_format(params.output_format)
                if not fmt_valid:
                    result.add_error("output_format", fmt_msg)
            else:
                result.add_error("output_format", "Output format is required. Usage: site_name export Excel")

    # Cross-field check
    if cmd_type == CommandType.CREATE_SITE:
        if params.site_name and params.url:
            if params.site_name.lower() in params.url.lower():
                result.add_warning("Site name looks like part of the URL, double-check it is correct.")

    # Update command status on success
    if result.is_valid:
        command.mark_valid()

    return result

