"use client";

import { ErrorZona } from "@/components/estados/ErrorZona";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <ErrorZona error={error} reset={reset} inicio="/nutriologo/inicio" />
  );
}
