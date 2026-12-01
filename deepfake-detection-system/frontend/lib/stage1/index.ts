import { Stage1Report } from "../../types/forensics";
import { detectMediaType } from "../mediaType";
import { runAudioStage1 } from "./audioForensics";
import { runImageStage1 } from "./imageForensics";
import { runVideoStage1 } from "./videoForensics";

export async function runStage1(
  file: File,
  sha256: string
): Promise<Stage1Report> {
  const mediaType = detectMediaType(file);
  if (mediaType === "image") {
    return runImageStage1(file, sha256);
  }
  if (mediaType === "video") {
    return runVideoStage1(file, sha256);
  }
  return runAudioStage1(file, sha256);
}
