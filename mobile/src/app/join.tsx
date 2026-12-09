// Deep link from a family invite: carebridge://join?i=<code>
import { Redirect, useLocalSearchParams } from "expo-router";

export default function Join() {
  const { i } = useLocalSearchParams<{ i?: string }>();
  return <Redirect href={{ pathname: "/login", params: { mode: "family", code: i ?? "" } }} />;
}
