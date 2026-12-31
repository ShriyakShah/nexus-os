"""Runtime interface labels for the native NEXUS surface (i18n-only module)."""

from __future__ import annotations

LANGUAGES = ("en", "de", "es", "zh")

TEXT: dict[str, dict[str, str]] = {
    "en": {
        "ready": "READY",
        "listening": "LISTENING...",
        "thinking": "THINKING...",
        "speaking": "SPEAKING...",
        "connecting": "CONNECTING...",
        "executing": "WORKING",
        "sleeping": "SLEEPING",
        "waking": "WAKING...",
        "error": "ERROR",
        "placeholder": "Ask NEXUS...",
        "send": "Send",
        "talk": "Talk",
        "hangup": "Hang up",
        "mute": "Mute",
        "unmute": "Unmute",
        "listen_on": "Mic on",
        "listen_off": "Mic off",
        "workspace": "Workspace",
        "settings": "Settings",
        "minimize": "Minimize",
        "hide": "Hide",
        "sleep": "Sleep",
        "wake": "Wake",
        "exit": "Exit NEXUS",
        "retry": "Retry",
        "powered": "Powered by NEXUS",
        "mic_on": "MIC ON",
        "mic_off": "MIC OFF",
        "clap_on": "CLAP ON",
        "empty_transcript": "Speak naturally or type a message.",
        "voice_unavailable": "Voice is unavailable. Check the microphone and try again.",
        "text_unavailable": "Text input is not connected.",
        "settings_unavailable": "Settings are not connected.",
        "exit_unavailable": "Exit is not connected.",
        "session_error": "The voice session ended with an error.",
        "clap_unavailable": "Two-clap wake is unavailable on this device.",
    },
    "de": {
        "ready": "BEREIT",
        "listening": "HÖRT ZU...",  # i18n-allow
        "thinking": "DENKT NACH...",  # i18n-allow
        "speaking": "SPRICHT...",  # i18n-allow
        "connecting": "VERBINDET...",  # i18n-allow
        "executing": "ARBEITET",  # i18n-allow
        "sleeping": "SCHLÄFT",  # i18n-allow
        "waking": "WACHT AUF...",  # i18n-allow
        "error": "FEHLER",
        "placeholder": "Frag NEXUS...",  # i18n-allow
        "send": "Senden",  # i18n-allow
        "talk": "Sprechen",  # i18n-allow
        "hangup": "Auflegen",  # i18n-allow
        "mute": "Stumm",  # i18n-allow
        "unmute": "Ton an",  # i18n-allow
        "listen_on": "Mikro an",  # i18n-allow
        "listen_off": "Mikro aus",  # i18n-allow
        "workspace": "Workspace",
        "settings": "Einstellungen",  # i18n-allow
        "minimize": "Minimieren",  # i18n-allow
        "hide": "Ausblenden",  # i18n-allow
        "sleep": "Schlafen",  # i18n-allow
        "wake": "Aufwecken",  # i18n-allow
        "exit": "NEXUS beenden",  # i18n-allow
        "retry": "Erneut",  # i18n-allow
        "powered": "Unterstützt von NEXUS",  # i18n-allow
        "mic_on": "MIKRO AN",  # i18n-allow
        "mic_off": "MIKRO AUS",  # i18n-allow
        "clap_on": "KLATSCHEN AN",  # i18n-allow
        "empty_transcript": "Sprich ganz natürlich oder schreib eine Nachricht.",  # i18n-allow
        "voice_unavailable": (  # i18n-allow
            "Spracheingabe nicht verfügbar. Prüfe das Mikrofon und versuche es erneut."  # i18n-allow
        ),
        "text_unavailable": "Texteingabe ist nicht verbunden.",  # i18n-allow
        "settings_unavailable": "Einstellungen sind nicht verbunden.",  # i18n-allow
        "exit_unavailable": "Beenden ist nicht verbunden.",  # i18n-allow
        "session_error": "Die Sprachsitzung wurde mit einem Fehler beendet.",  # i18n-allow
        "clap_unavailable": "Zweimaliges Klatschen ist auf diesem Gerät nicht verfügbar.",  # i18n-allow
    },
    "es": {
        "ready": "LISTO",
        "listening": "ESCUCHANDO...",  # i18n-allow
        "thinking": "PENSANDO...",  # i18n-allow
        "speaking": "HABLANDO...",  # i18n-allow
        "connecting": "CONECTANDO...",  # i18n-allow
        "executing": "TRABAJANDO",  # i18n-allow
        "sleeping": "DURMIENDO",  # i18n-allow
        "waking": "DESPERTANDO...",  # i18n-allow
        "error": "ERROR",
        "placeholder": "Pregunta a NEXUS...",  # i18n-allow
        "send": "Enviar",  # i18n-allow
        "talk": "Hablar",  # i18n-allow
        "hangup": "Colgar",  # i18n-allow
        "mute": "Silenciar",  # i18n-allow
        "unmute": "Activar sonido",  # i18n-allow
        "listen_on": "Micrófono activado",  # i18n-allow
        "listen_off": "Micrófono desactivado",  # i18n-allow
        "workspace": "Workspace",
        "settings": "Ajustes",  # i18n-allow
        "minimize": "Minimizar",  # i18n-allow
        "hide": "Ocultar",  # i18n-allow
        "sleep": "Dormir",  # i18n-allow
        "wake": "Despertar",  # i18n-allow
        "exit": "Salir de NEXUS",  # i18n-allow
        "retry": "Reintentar",  # i18n-allow
        "powered": "Con tecnología de NEXUS",  # i18n-allow
        "mic_on": "MICRÓFONO ACTIVADO",  # i18n-allow
        "mic_off": "MICRÓFONO DESACTIVADO",  # i18n-allow
        "clap_on": "PALMAS ACTIVADAS",  # i18n-allow
        "empty_transcript": "Habla con naturalidad o escribe un mensaje.",  # i18n-allow
        "voice_unavailable": (  # i18n-allow
            "La voz no está disponible. Revisa el micrófono e inténtalo de nuevo."  # i18n-allow
        ),
        "text_unavailable": "La entrada de texto no está conectada.",  # i18n-allow
        "settings_unavailable": "Los ajustes no están conectados.",  # i18n-allow
        "exit_unavailable": "La salida no está conectada.",  # i18n-allow
        "session_error": "La sesión de voz terminó con un error.",  # i18n-allow
        "clap_unavailable": "El activado con dos palmadas no está disponible en este dispositivo.",  # i18n-allow
    },
    "zh": {
        "ready": "就绪",
        "listening": "正在聆听...",
        "thinking": "正在思考...",
        "speaking": "正在说话...",
        "connecting": "正在连接...",
        "executing": "正在工作",
        "sleeping": "休眠中",
        "waking": "正在唤醒...",
        "error": "错误",
        "placeholder": "询问 NEXUS...",
        "send": "发送",
        "talk": "说话",
        "hangup": "挂断",
        "mute": "静音",
        "unmute": "取消静音",
        "listen_on": "麦克风开",
        "listen_off": "麦克风关",
        "workspace": "工作区",
        "settings": "设置",
        "minimize": "最小化",
        "hide": "隐藏",
        "sleep": "休眠",
        "wake": "唤醒",
        "exit": "退出 NEXUS",
        "retry": "重试",
        "powered": "由 NEXUS 提供支持",
        "mic_on": "麦克风开",
        "mic_off": "麦克风关",
        "clap_on": "拍手唤醒开",
        "empty_transcript": "自然说话或输入消息。",
        "voice_unavailable": "语音不可用。请检查麦克风后重试。",
        "text_unavailable": "文本输入尚未连接。",
        "settings_unavailable": "设置尚未连接。",
        "exit_unavailable": "退出尚未连接。",
        "session_error": "语音会话因错误结束。",
        "clap_unavailable": "此设备不支持拍两次手唤醒。",
    },
}


def normalize_language(language: object) -> str:
    candidate = str(language or "").strip().lower()
    return candidate if candidate in LANGUAGES else "en"


def label(language: object, key: str) -> str:
    selected = normalize_language(language)
    return TEXT[selected].get(key) or TEXT["en"].get(key, key)


__all__ = ["LANGUAGES", "TEXT", "label", "normalize_language"]
