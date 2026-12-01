const HEADER_SCAN_BYTES = 131072; // 128 KB

export async function scanBinaryHeaderStrings(file: File): Promise<string> {
  const slice = file.slice(0, Math.min(file.size, HEADER_SCAN_BYTES));
  const buffer = await slice.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  let ascii = "";
  for (let i = 0; i < bytes.length; i++) {
    const code = bytes[i];
    ascii += code >= 32 && code <= 126 ? String.fromCharCode(code) : " ";
  }
  return ascii;
}
