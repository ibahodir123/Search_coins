"""Streamlit app for searching coins with manual API key validation."""
from __future__ import annotations

from dataclasses import dataclass

import streamlit as st


@dataclass
class ValidationResult:
    """Container for API key validation result."""

    is_valid: bool
    message: str


class DummyClient:
    """Simple client stub that emulates API key validation and analysis.

    The original project uses a richer client that talks to cryptocurrency
    exchanges.  For the purpose of this kata we only need enough behaviour to
    showcase the UI logic around validation and running the analysis.
    """

    def validate_api_keys(self, api_key: str, api_secret: str) -> ValidationResult:
        api_key = (api_key or "").strip()
        api_secret = (api_secret or "").strip()
        if not api_key and not api_secret:
            return ValidationResult(False, "Введите API ключ и секрет, затем нажмите «Проверить ключи».")
        if not api_key:
            return ValidationResult(False, "Отсутствует API ключ. Укажите значение и повторите проверку.")
        if not api_secret:
            return ValidationResult(False, "Отсутствует секретный ключ. Укажите значение и повторите проверку.")
        if len(api_key) < 5 or len(api_secret) < 5:
            return ValidationResult(False, "Похоже, что один из ключей слишком короткий. Проверьте ввод и повторите.")
        return ValidationResult(True, "Ключи проверены. Теперь можно запускать анализ.")

    def run_analysis(self, api_key: str, api_secret: str) -> str:
        """Return a placeholder analysis summary."""

        return (
            "Анализ успешно выполнен с переданными ключами. "
            "(Для демонстрации используются заглушечные данные.)"
        )


def ensure_state_defaults() -> None:
    """Prepare default values in ``st.session_state``."""

    defaults = {
        "api_key": "",
        "api_secret": "",
        "api_key_last_committed": "",
        "api_secret_last_committed": "",
        "validation_status": None,
        "validation_message": "",
        "analysis_result": None,
        "keys_changed": False,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def handle_key_changes() -> bool:
    """Detect and process API key changes.

    Returns ``True`` when user modified either key since the last validation.
    """

    api_key_changed = st.session_state.api_key != st.session_state.api_key_last_committed
    api_secret_changed = st.session_state.api_secret != st.session_state.api_secret_last_committed
    if api_key_changed or api_secret_changed:
        st.session_state.api_key_last_committed = st.session_state.api_key
        st.session_state.api_secret_last_committed = st.session_state.api_secret
        st.session_state.validation_status = None
        st.session_state.analysis_result = None
        st.session_state.keys_changed = True
        st.session_state.validation_message = (
            "Ключи изменены. Нажмите «Проверить ключи», чтобы подтвердить их перед запуском анализа."
        )
        return True

    return False


def render_validation_message() -> None:
    """Display the current validation message, if any."""

    message = st.session_state.validation_message
    status = st.session_state.validation_status
    if not message:
        return

    if status is True:
        st.success(message)
    elif status is False:
        st.error(message)
    else:
        st.warning(message)


client = DummyClient()


def main() -> None:
    st.set_page_config(page_title="Search Coins", layout="wide")

    ensure_state_defaults()

    st.title("Search Coins")
    st.caption(
        "Проверка API-ключей выполняется только по запросу. "
        "После изменения ключей необходимо повторно нажать «Проверить ключи»."
    )

    st.session_state.api_key = st.text_input("API ключ", key="api_key_widget", value=st.session_state.api_key)
    st.session_state.api_secret = st.text_input(
        "Секретный ключ", key="api_secret_widget", value=st.session_state.api_secret, type="password"
    )

    # Synchronise widget state back to canonical variables.
    st.session_state.api_key = st.session_state.api_key_widget
    st.session_state.api_secret = st.session_state.api_secret_widget

    handle_key_changes()

    if st.session_state.keys_changed:
        st.info("Ключи обновлены. Их необходимо проверить перед запуском анализа.")

    if st.button("Проверить ключи"):
        with st.spinner("Выполняем проверку ключей..."):
            result = client.validate_api_keys(st.session_state.api_key, st.session_state.api_secret)
        st.session_state.validation_status = result.is_valid
        st.session_state.validation_message = result.message
        st.session_state.keys_changed = False

    render_validation_message()

    run_analysis = st.button("Запустить анализ")

    if run_analysis:
        if st.session_state.validation_status is not True:
            if st.session_state.validation_status is None:
                st.warning("Сначала проверьте ключи кнопкой «Проверить ключи». Анализ не запущен.")
            else:
                st.error("Проверка ключей завершилась с ошибкой. Исправьте ключи и выполните проверку повторно.")
        else:
            with st.spinner("Запускаем анализ..."):
                st.session_state.analysis_result = client.run_analysis(
                    st.session_state.api_key, st.session_state.api_secret
                )
            st.success("Анализ завершён. Результаты приведены ниже.")

    if st.session_state.analysis_result:
        st.subheader("Результаты анализа")
        st.write(st.session_state.analysis_result)


if __name__ == "__main__":
    main()