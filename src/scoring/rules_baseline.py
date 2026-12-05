"""Deterministic recommendations from the governed priors and validated As-Is data."""

import re
from dataclasses import dataclass
from decimal import Decimal

from .baseline_table import load_baseline_table
from .contract import BaselineTable, Evidence, ModelStatus, Process, RoleStatus, ScoringConfig, StepScore, Technology
from .evidence import verify_evidence


@dataclass(frozen=True)
class Proposal:
    technology: Technology
    rationale: str
    limitation: str
    effect: str


_KEEP = "В расчёте сохраняются исходные длительности."
_QUEUE = ("Если согласовать время передачи и разбора очереди, ожидание может сократиться. "
          "Проверить это можно по времени поступления и начала обработки.")
_RULE_ACTIONS = {
    "data_lookup": "Попробовать получать нужные поля по идентификатору записи из исходной системы.",
    "data_entry": "Проверить, можно ли переносить поля из источника по явному соответствию и валидировать их на входе.",
    "rule_check": "Описать условия проверки в виде правил и направлять расхождения на разбор.",
}
# Only opt into language work when the description identifies content to interpret or compose.
# An action type alone cannot distinguish a narrative report from a table of totals.
_CONTENT_MARKERS = {
    "llm_assistant": re.compile(r"\b(пояснен|объяснен|комментари|обоснова|пояснит|свободн\w* текст|narrative|commentary)"),
    "ocr_llm_human_review": re.compile(r"\b(содержани|рукопис|скан|неструктур|изображен|свободн\w* текст|unstructured|scanned)"),
}
_NEGATION = re.compile(r"\b(без|не|нет|исключая|without|no|not)\b")


def _describes_content(description: str, marker: re.Pattern[str]) -> bool:
    # A negated mention (e.g. «без свободного текста») is insufficient evidence.
    clauses = re.split(r"[.;,!?\n]", description.casefold().replace("ё", "е"))
    return any(marker.search(clause) and not _NEGATION.search(clause) for clause in clauses)


def _recommend(step: dict, prior: Technology, signals: list[str], table: BaselineTable) -> Proposal:
    policy = step["automation_policy"]
    if policy == "manual_only":
        rationale = "Политика шага закрепляет выполнение и решение за человеком."
        if "high_error_rate" in signals:
            rationale += " Разобрать ошибки с исполнителем и уточнить инструкцию по спорным случаям."
        elif "heavy_active" in signals:
            rationale += " Выяснить у исполнителя, какие операции занимают основное рабочее время."
        return Proposal("manual", rationale,
                        "Любое изменение порядка работы должно сохранять ответственность исполнителя.", _KEEP)

    if set(signals) == {"long_wait"}:
        return Proposal("none", "Диагностика выделила ожидание до начала работы. Проверить очередь и расписание передачи.",
                        "Гипотезу о расписании нужно сверить с порядком передачи работы.", _KEEP)

    if step["role"] in table.already_automated_roles:
        if policy == "allow" and step["processing_min"] <= table.max_processing_min and not signals:
            return Proposal("none", "Шаг уже выполняет сервис, обработка короткая, диагностические пороги не превышены.",
                            "Новый инструмент имеет смысл оценивать при появлении задержек или ошибок.", _KEEP)
        return Proposal("none", "Сохранить текущий сервис. Перед изменением проверить его журнал выполнения и исключения.",
                        "По роли и длительности нельзя установить причину задержки или ошибки.", _KEEP)

    if step["processing_min"] == 0:
        return Proposal("none", "В исходном процессе на выполнение шага отведено 0 минут.",
                        "Для оценки изменений нужны сведения о фактической обработке и причинах исключений.", _KEEP)

    if prior in _CONTENT_MARKERS:
        if not _describes_content(step.get("description", ""), _CONTENT_MARKERS[prior]):
            return Proposal("none", "Уточнить, какие поля или части текста требуют интерпретации. "
                            "Для фиксированной формы сначала проверить шаблон или явные правила.",
                            "Тип операции сам по себе не показывает, нужен ли разбор свободного текста.", _KEEP)

    if prior == "rules_api":
        return Proposal(prior, _RULE_ACTIONS.get(step["action_type"], "Проверить возможность описать операцию явными правилами."),
                        "Нужны доступ к исходным полям и согласованные правила обработки исключений.",
                        "Если правила покроют типовые записи, на их обработку может уходить меньше рабочего времени.")
    if prior == "template_automation":
        return Proposal(prior, "Проверить отправку по шаблону с подстановкой полей и выбором получателя по правилу.",
                        "Нужны проверенные адресаты, шаблон и порядок обработки исключений.",
                        "При повторном использовании шаблона подготовка типового сообщения может стать быстрее.")
    if prior == "ocr_llm_human_review":
        return Proposal(prior, "Попробовать извлечение и разбор содержания документов с привязкой к оригиналу.",
                        "Распознавание может исказить реквизиты или пропустить фрагмент. Сотрудник сверяет результат с оригиналом.",
                        "Если сверка извлечённых данных занимает меньше времени, чем разбор с нуля, подготовка может ускориться.")
    if prior == "llm_assistant":
        return Proposal(prior, "Использовать проверенные данные для черновика текстового пояснения. Цифры брать из источника.",
                        "Черновик может содержать ошибочное объяснение. Перед выпуском нужна проверка фактов и выводов.",
                        "Если правка черновика займёт меньше времени, чем подготовка текста с нуля, трудозатраты могут снизиться.")
    if prior == "manual":
        return Proposal(prior, "Сохранить работу за исполнителем. По имеющимся полям нельзя задать надёжное правило решения.",
                        "Для нового способа выполнения потребуются критерии решения и разбор исключений.", _KEEP)
    if prior == "rpa":
        return Proposal(prior, "Проверить повторяемость действий в интерфейсе перед пробой программного робота.",
                        "Нужны стабильный интерфейс и известный порядок действий при сбое.",
                        "Если одинаковые операции повторяются, робот может сократить время их ручного выполнения.")
    # A prior alone does not establish a large, repetitive workload for classic ML (Q14).
    return Proposal("none", "Сохранить способ выполнения до проверки оснований для изменения.",
                    "Табличной оценки недостаточно, чтобы обосновать внедрение технологии.", _KEEP)


def _finding(step: dict, signals: list[str]) -> str:
    facts = []
    if "long_wait" in signals:
        facts.append(f"Ожидание занимает {step['waiting_min']} мин при {step['processing_min']} мин работы.")
    if "heavy_active" in signals:
        facts.append(f"На обработку приходится существенная доля активного времени процесса ({step['processing_min']} мин).")
    if "high_error_rate" in signals and "error_rate" in step:
        percent = format((Decimal(str(step["error_rate"])) * 100).normalize(), "f").replace(".", ",")
        facts.append(f"Доля ошибок выше диагностического порога или равна ему ({percent}%).")
    return " ".join(facts) or "По имеющимся показателям диагностические пороги не достигнуты."


def _human_control(step: dict, technology: Technology) -> str | None:
    if step["automation_policy"] != "human_review" or technology in {"manual", "none"}:
        return None
    role = step["role"].strip()
    actor = f"Исполнитель «{role}»" if role else "Ответственный сотрудник"
    if technology == "llm_assistant":
        return f"{actor} сверяет факты и цифры черновика с источником и утверждает текст перед передачей."
    if technology == "ocr_llm_human_review":
        return f"{actor} сверяет извлечённые поля с оригиналами и подтверждает результат до передачи."
    return f"{actor} сверяет результат с исходной записью, разбирает расхождения и подтверждает передачу."


def _step_evidence(
    index: int, step: dict, signals: list[str], technology: Technology, table: BaselineTable,
) -> list[Evidence]:
    supports = {"manual": "human-needed", "none": "keep-current"}.get(technology, "AI-suitable")
    policy = step["automation_policy"]
    fields = {
        "action_type": supports,
        "automation_policy": "human-needed" if policy != "allow" else supports,
        "processing_min": supports,
    }
    service_step = step["role"] in table.already_automated_roles
    if service_step:
        fields["role"] = "keep-current"
    elif policy == "human_review" and step["role"].strip():
        fields["role"] = "human-needed"
    if service_step or "long_wait" in signals:
        fields["waiting_min"] = "keep-current"
    if (service_step or "high_error_rate" in signals) and "error_rate" in step:
        fields["error_rate"] = supports
    prior = table.by_action_type[step["action_type"]].recommended_technology
    if prior in _CONTENT_MARKERS and step.get("description", "").strip():
        fields["description"] = supports
    return [
        Evidence(field=f"steps[{index}].{key}", quote=str(step[key]), supports=meaning)
        for key, meaning in fields.items()
    ]


class RulesBaselineService:
    """Standalone rules backend; the same step results can be reused by model runners."""

    def __init__(self, *, table: BaselineTable | None = None) -> None:
        self._table = load_baseline_table() if table is None else table.model_copy(deep=True)

    def get_baseline_table(self) -> BaselineTable:
        return self._table.model_copy(deep=True)

    def models_available(self) -> ModelStatus:
        detail = "Режим правил работает локально. Доступность сервера моделей не проверялась."
        roles = {role: RoleStatus(state="unchecked", detail=detail) for role in ("scorer_1", "scorer_2", "arbiter")}
        return ModelStatus(**roles)

    def score_process(self, process: Process, cfg: ScoringConfig) -> list[StepScore]:
        reason = ("Пользователь выбрал расчёт по правилам." if cfg.mode == "rules_only"
                  else "Подключён локальный расчёт по правилам. Модели не вызывались.")
        results = []
        for index, step in enumerate(process["steps"]):
            signals = cfg.signals_by_step.get(step["step_id"], [])
            entry = self._table.by_action_type[step["action_type"]]
            proposal = _recommend(step, entry.recommended_technology, signals, self._table)
            citations = _step_evidence(index, step, signals, proposal.technology, self._table)
            checked = verify_evidence(process, step["step_id"], citations)
            effect = proposal.effect
            if "long_wait" in signals:
                effect = f"{effect} {_QUEUE}"
            results.append(StepScore(
                step_id=step["step_id"], automation_policy=step["automation_policy"],
                score=entry.score, rules_baseline=entry.score, source="rules_fallback",
                resolved_by="rules_fallback", fallback_reason=reason,
                finding=_finding(step, signals), signals=signals, verified_evidence=checked.verified_evidence,
                recommended_technology=proposal.technology, rationale=proposal.rationale,
                limitation=proposal.limitation, effect_hypothesis=effect,
                human_control=_human_control(step, proposal.technology),
            ))
        return results
