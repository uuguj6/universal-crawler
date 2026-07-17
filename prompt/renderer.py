"""PromptRenderer — Prompt 渲染器"""

from __future__ import annotations

from prompt.models import PromptTemplate, PromptResponse


class PromptRenderer:
    """Prompt 渲染器

    将模板中的变量占位符替换为实际值。
    例如: {{site_name}} → "淘宝"
    """

    def render(self, template: PromptTemplate, variables: dict[str, str]) -> PromptResponse:
        missing = [v.name for v in template.variables if v.required and v.name not in variables]

        rendered_system = self._render_text(template.system_template, variables)
        rendered_user = self._render_text(template.user_template, variables)

        return PromptResponse(
            success=len(missing) == 0,
            rendered_system=rendered_system,
            rendered_user=rendered_user,
            template_id=template.template_id,
            template_name=template.name,
            missing_variables=missing,
        )

    def _render_text(self, text: str, variables: dict[str, str]) -> str:
        result = text
        for key, val in variables.items():
            result = result.replace("{{" + key + "}}", val)
        return result
