import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { useT } from "@/i18n";
import {
  SettingsCard,
  SettingsNote,
  SettingsRow,
  SettingsSection,
  SettingsValue,
} from "@/views/settings/SettingsLayout";

interface ClapState {
  enabled: boolean;
  consent: boolean;
  sensitivity: number;
  window_ms: number;
  available: boolean;
  reason: string;
  running: boolean;
  local_only: boolean;
}

const DEFAULT_STATE: ClapState = {
  enabled: false,
  consent: false,
  sensitivity: 0.5,
  window_ms: 420,
  available: true,
  reason: "",
  running: false,
  local_only: true,
};

/**
 * Optional local-only two-clap wake. Disabled by default; enabling asks for
 * explicit microphone consent and the backend refuses to fake support when
 * the audio backend is missing.
 */
export function ClapWakePanel() {
  const t = useT();
  const [state, setState] = useState<ClapState>(DEFAULT_STATE);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confirmConsent, setConfirmConsent] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    try {
      const res = await fetch("/api/settings/clap-wake");
      const data = (await res.json().catch(() => null)) as Partial<ClapState> | null;
      if (res.ok && data) setState((prev) => ({ ...prev, ...data }));
    } catch {
      // Keep conservative defaults; the save path reports real failures.
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function save(payload: Record<string, unknown>) {
    setSaving(true);
    setError("");
    try {
      const res = await fetch("/api/settings/clap-wake", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = (await res.json().catch(() => null)) as
        | (Partial<ClapState> & { detail?: string })
        | null;
      if (!res.ok) {
        setError(data?.detail || t("settings_view.clap_wake.save_error"));
        return;
      }
      if (data) setState((prev) => ({ ...prev, ...data }));
      if (data?.reason) setError(String(data.reason));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  function onToggle(next: boolean) {
    setError("");
    if (!next) {
      setConfirmConsent(false);
      void save({ enabled: false, sensitivity: state.sensitivity, window_ms: state.window_ms });
      return;
    }
    if (!state.consent) {
      setConfirmConsent(true);
      return;
    }
    void save({
      enabled: true,
      consent: true,
      sensitivity: state.sensitivity,
      window_ms: state.window_ms,
    });
  }

  return (
    <SettingsSection
      title={t("settings_view.clap_wake.title")}
      description={t("settings_view.clap_wake.description")}
    >
      <SettingsCard>
        <SettingsRow
          title={t("settings_view.clap_wake.enabled_title")}
          description={
            state.available
              ? t("settings_view.clap_wake.enabled_hint")
              : t("settings_view.clap_wake.unavailable_hint")
          }
          control={
            <Switch
              checked={state.enabled}
              disabled={loading || saving || (!state.available && !state.enabled)}
              aria-label={t("settings_view.clap_wake.enabled_title")}
              onCheckedChange={onToggle}
            />
          }
        >
          {!state.available && state.reason && (
            <SettingsNote tone="warning">
              {t("settings_view.clap_wake.unavailable").replace("{0}", state.reason)}
            </SettingsNote>
          )}
          {confirmConsent && (
            <SettingsNote tone="warning">
              <p>{t("settings_view.clap_wake.consent_body")}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <Button
                  size="sm"
                  disabled={saving}
                  onClick={() => {
                    setConfirmConsent(false);
                    void save({
                      enabled: true,
                      consent: true,
                      sensitivity: state.sensitivity,
                      window_ms: state.window_ms,
                    });
                  }}
                >
                  {t("settings_view.clap_wake.consent_confirm")}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirmConsent(false)}>
                  {t("settings_view.clap_wake.cancel")}
                </Button>
              </div>
            </SettingsNote>
          )}
          {state.enabled && (
            <p className="text-sm text-muted-foreground">
              {state.running
                ? t("settings_view.clap_wake.listening_on")
                : t("settings_view.clap_wake.listening_off")}
            </p>
          )}
          {error && <p className="text-sm text-destructive">{error}</p>}
        </SettingsRow>

        <SettingsRow
          title={t("settings_view.clap_wake.sensitivity_title")}
          description={t("settings_view.clap_wake.sensitivity_hint")}
          control={
            <SettingsValue>{Math.round(state.sensitivity * 100)}%</SettingsValue>
          }
        >
          <input
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={state.sensitivity}
            disabled={saving}
            aria-label={t("settings_view.clap_wake.sensitivity_title")}
            className="w-full accent-primary"
            onChange={(e) =>
              setState((prev) => ({ ...prev, sensitivity: Number(e.target.value) }))
            }
          />
        </SettingsRow>

        <SettingsRow
          title={t("settings_view.clap_wake.window_title")}
          description={t("settings_view.clap_wake.window_hint")}
          control={<SettingsValue>{state.window_ms} ms</SettingsValue>}
        >
          <input
            type="range"
            min={180}
            max={1200}
            step={20}
            value={state.window_ms}
            disabled={saving}
            aria-label={t("settings_view.clap_wake.window_title")}
            className="w-full accent-primary"
            onChange={(e) =>
              setState((prev) => ({ ...prev, window_ms: Number(e.target.value) }))
            }
          />
          <Button
            size="sm"
            disabled={saving || loading}
            onClick={() =>
              void save({
                enabled: state.enabled,
                sensitivity: state.sensitivity,
                window_ms: state.window_ms,
              })
            }
          >
            {saving ? t("settings_view.clap_wake.saving") : t("settings_view.clap_wake.save")}
          </Button>
        </SettingsRow>
      </SettingsCard>
    </SettingsSection>
  );
}
