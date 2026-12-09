// Deep link from the QR on the discharge sheet: carebridge://claim?k=<code>
import { Redirect, useLocalSearchParams } from "expo-router";

export default function Claim() {
  const { k } = useLocalSearchParams<{ k?: string }>();
  return <Redirect href={{ pathname: "/login", params: { mode: "patient", code: k ?? "" } }} />;
}
