import { MediaType } from "../types/forensics";

export function detectMediaType(file: File): MediaType {
  if (
    file.type.startsWith("image/") ||
    /\.(jpg|jpeg|png|webp|gif|bmp|avif)$/i.test(file.name)
  ) {
    return "image";
  }
  if (
    file.type.startsWith("video/") ||
    /\.(mp4|webm|mov|mkv|avi|m4v)$/i.test(file.name)
  ) {
    return "video";
  }
  return "audio";
}

export function isSupportedMediaFile(file: File): boolean {
  if (
    file.type.startsWith("image/") ||
    file.type.startsWith("video/") ||
    file.type.startsWith("audio/")
  ) {
    return true;
  }
  return /\.(jpg|jpeg|png|webp|gif|bmp|avif|mp4|webm|mov|mkv|avi|m4v|wav|mp3|ogg|flac|aac|m4a)$/i.test(
    file.name
  );
}
