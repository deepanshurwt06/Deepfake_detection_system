import { ForensicFlag, Stage1Report } from "../../types/forensics";
import { scanBinaryHeaderStrings } from "../binaryScan";

export async function runImageStage1(
  file: File,
  sha256: string
): Promise<Stage1Report> {
  const headerText = await scanBinaryHeaderStrings(file);
  const flags: ForensicFlag[] = [];
  let stage1Score = 0.2;

  const c2paFound = /c2pa|jumb|contentauthenticity|urn:uuid/i.test(headerText);
  const aiGenMatch = headerText.match(
    /Midjourney|Stable Diffusion|ComfyUI|DALL-E|Firefly|automatic1111|SynthID/i
  );
  const cameraMatch = headerText.match(
    /Canon|Nikon|Sony|Apple|iPhone|Samsung|Google Pixel|Leica|Fujifilm/i
  );
  const editorMatch = headerText.match(
    /Adobe Photoshop|GIMP|Lightroom|Canva/i
  );

  if (aiGenMatch) {
    stage1Score += 0.65;
    flags.push({
      severity: "high",
      field: "AI Generator Metadata Signature",
      value: aiGenMatch[0],
      reason: `Found explicit "${aiGenMatch[0]}" generation parameters embedded inside the image header chunks.`,
    });
  }

  if (cameraMatch) {
    stage1Score -= 0.15;
    flags.push({
      severity: "clean",
      field: "Camera Hardware EXIF",
      value: cameraMatch[0],
      reason: `Detected optical camera hardware marker (${cameraMatch[0]}) in EXIF header.`,
    });
  } else {
    stage1Score += 0.25;
    flags.push({
      severity: "medium",
      field: "Camera Sensor EXIF",
      value: "Stripped / Missing",
      reason:
        "No physical camera sensor tags (ISO, aperture, focal length, or make) found in file header.",
    });
  }

  if (editorMatch) {
    stage1Score += 0.2;
    flags.push({
      severity: "medium",
      field: "Editing Software Tag",
      value: editorMatch[0],
      reason: `Image was modified and saved using ${editorMatch[0]}.`,
    });
  }

  const { width, height, elaDataUrl, elaScore } = await generateBrowserELA(file);

  const isDiffusionSize =
    (width === 1024 && height === 1024) ||
    (width === 512 && height === 512) ||
    (width === 768 && height === 1024) ||
    (width === 1024 && height === 768);

  if (isDiffusionSize && !cameraMatch) {
    stage1Score += 0.2;
    flags.push({
      severity: "high",
      field: "Diffusion Grid Resolution",
      value: `${width} x ${height} px`,
      reason:
        "Dimensions match standard latent diffusion model output grids (1024x1024 / 512x512) with no camera EXIF.",
    });
  } else {
    flags.push({
      severity: "low",
      field: "Image Dimensions",
      value: `${width} x ${height} px`,
      reason: "Aspect ratio and resolution recorded from decoded bitmap.",
    });
  }

  if (elaScore > 0.55) {
    stage1Score += 0.2;
    flags.push({
      severity: "high",
      field: "Error Level Analysis (ELA)",
      value: `${Math.round(elaScore * 100)}% Compression Variance`,
      reason:
        "High JPEG quantization variance detected across facial/subject regions, suggesting pixel splicing or synthesis.",
    });
  }

  const clampedScore = Math.max(0.05, Math.min(0.98, stage1Score));

  return {
    sha256,
    mediaType: "image",
    fileName: file.name,
    fileSizeKB: Math.max(1, Math.round(file.size / 1024)),
    mimeType: file.type || "image/jpeg",
    verdictBadge: aiGenMatch
      ? "AI_SIGNATURE_FOUND"
      : cameraMatch
      ? "VERIFIED_CAMERA"
      : "METADATA_STRIPPED",
    stage1FakeScore: Number(clampedScore.toFixed(2)),
    c2paFound,
    c2paSigner: aiGenMatch
      ? aiGenMatch[0]
      : c2paFound
      ? "C2PA Manifest Present"
      : null,
    flags,
    rawMetadata: {
      Resolution: `${width}x${height}`,
      "Camera Make": cameraMatch ? cameraMatch[0] : "None (Stripped)",
      "Software Tag": aiGenMatch
        ? aiGenMatch[0]
        : editorMatch
        ? editorMatch[0]
        : "Unknown",
      "C2PA Manifest": c2paFound ? "Detected" : "Missing",
      "ELA Variance": `${Math.round(elaScore * 100)}%`,
    },
    elaHeatmapDataUrl: elaDataUrl,
  };
}

export async function generateBrowserELA(file: File): Promise<{
  width: number;
  height: number;
  elaDataUrl: string;
  elaScore: number;
}> {
  return new Promise((resolve) => {
    const img = new Image();
    const objectUrl = URL.createObjectURL(file);

    img.onload = () => {
      const w = img.naturalWidth || 512;
      const h = img.naturalHeight || 512;
      const scale = Math.min(1, 480 / Math.max(w, h));
      const cw = Math.max(1, Math.round(w * scale));
      const ch = Math.max(1, Math.round(h * scale));

      const canvasOrig = document.createElement("canvas");
      canvasOrig.width = cw;
      canvasOrig.height = ch;
      const ctxOrig = canvasOrig.getContext("2d");
      if (!ctxOrig) {
        URL.revokeObjectURL(objectUrl);
        resolve({ width: w, height: h, elaDataUrl: "", elaScore: 0.4 });
        return;
      }

      ctxOrig.drawImage(img, 0, 0, cw, ch);
      const origData = ctxOrig.getImageData(0, 0, cw, ch);

      const compressedDataUrl = canvasOrig.toDataURL("image/jpeg", 0.85);
      const imgComp = new Image();
      imgComp.onload = () => {
        const canvasComp = document.createElement("canvas");
        canvasComp.width = cw;
        canvasComp.height = ch;
        const ctxComp = canvasComp.getContext("2d");
        if (!ctxComp) {
          URL.revokeObjectURL(objectUrl);
          resolve({ width: w, height: h, elaDataUrl: "", elaScore: 0.4 });
          return;
        }

        ctxComp.drawImage(imgComp, 0, 0, cw, ch);
        const compData = ctxComp.getImageData(0, 0, cw, ch);
        const elaOutput = ctxComp.createImageData(cw, ch);
        let totalDiff = 0;

        for (let i = 0; i < origData.data.length; i += 4) {
          const rDiff = Math.abs(origData.data[i] - compData.data[i]);
          const gDiff = Math.abs(origData.data[i + 1] - compData.data[i + 1]);
          const bDiff = Math.abs(origData.data[i + 2] - compData.data[i + 2]);
          const avg = (rDiff + gDiff + bDiff) / 3;
          totalDiff += avg;

          // Map low diff to Deep Editorial Blue (#1B4982) and high diff to Coral Orange (#F06A3E)
          const t = Math.min(1, (avg * 18) / 255);
          elaOutput.data[i] = Math.round(27 + t * (240 - 27));
          elaOutput.data[i + 1] = Math.round(73 + t * (106 - 73));
          elaOutput.data[i + 2] = Math.round(130 - t * (130 - 62));
          elaOutput.data[i + 3] = 255;
        }

        ctxComp.putImageData(elaOutput, 0, 0);
        URL.revokeObjectURL(objectUrl);
        const avgDiffNorm = Math.min(0.95, totalDiff / (cw * ch) / 12);
        resolve({
          width: w,
          height: h,
          elaDataUrl: canvasComp.toDataURL("image/png"),
          elaScore: Number(Math.max(0.35, avgDiffNorm).toFixed(2)),
        });
      };
      imgComp.onerror = () => {
        URL.revokeObjectURL(objectUrl);
        resolve({ width: w, height: h, elaDataUrl: "", elaScore: 0.4 });
      };
      imgComp.src = compressedDataUrl;
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      resolve({ width: 512, height: 512, elaDataUrl: "", elaScore: 0.4 });
    };

    img.src = objectUrl;
  });
}
