// Before approval: "reading", "waiting for doctor", or the rejection reason. Status only:
// in V2 the hospital desk uploads the summary, patients and family never do. No plan content here.
import { AlertTriangle } from "lucide-react-native";
import { useEffect, useRef, useState } from "react";
import { View } from "react-native";

import { AppText, Card, Notice, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { useT } from "@/lib/session";
import { colors } from "@/lib/theme";

export type DocStatus = "none" | "queued" | "processing" | "rejected" | "pending_review" | "approved";

const POLL_MS: Partial<Record<DocStatus, number>> = { queued: 4000, processing: 4000, pending_review: 15000 };

export function UploadStatus({ status, onChange }: { status: DocStatus; onChange: () => void }) {
  const t = useT();
  const [rejection, setRejection] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (status !== "rejected") return;
    api("/patient/rejection").then((r) => setRejection(r.message)).catch(() => {});
  }, [status]);

  // Keep checking while the document is being read or waiting for the doctor.
  useEffect(() => {
    const ms = POLL_MS[status];
    if (ms) timer.current = setTimeout(onChange, ms);
    return () => { if (timer.current) clearTimeout(timer.current); };
  }, [status, onChange]);

  return (
    <View className="gap-4">
      {status === "rejected" ? (
        <Notice tone="red" title={t("rejectedTitle")} icon={<AlertTriangle size={20} color={colors.alert} />}>
          {rejection ? `${rejection}\n${t("deskWillFix")}` : t("deskWillFix")}
        </Notice>
      ) : null}

      {status === "queued" || status === "processing" ? <Card><Spinner label={t("reading")} /></Card> : null}

      {status === "pending_review" ? (
        <Card className="items-center">
          <Spinner label={t("waitingTitle")} />
          <AppText className="text-center text-sm text-muted">{t("waitingHint")}</AppText>
        </Card>
      ) : null}

      {status === "none" ? <Notice tone="gray">{t("noSummaryYet")}</Notice> : null}
    </View>
  );
}
