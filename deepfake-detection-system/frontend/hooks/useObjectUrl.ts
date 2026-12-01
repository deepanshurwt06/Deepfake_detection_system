"use client";

import { useEffect, useState } from "react";

export function useObjectUrl(file: File | null): string {
  const [objectUrl, setObjectUrl] = useState<string>("");

  useEffect(() => {
    if (!file) {
      setObjectUrl("");
      return;
    }

    const nextUrl = URL.createObjectURL(file);
    setObjectUrl(nextUrl);

    return () => {
      URL.revokeObjectURL(nextUrl);
    };
  }, [file]);

  return objectUrl;
}
