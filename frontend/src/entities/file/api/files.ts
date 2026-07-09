import { apiGet, apiPostForm, getApiUrl } from "../../../shared/api/client";
import { FileItem } from "../model/types";


export function getFiles() {
  return apiGet<FileItem[]>("/files");
}


export function uploadFile(title: string, file: File) {
  const formData = new FormData();
  formData.append("title", title);
  formData.append("file", file);

  return apiPostForm<FileItem>("/files", formData);
}


export function getFileDownloadUrl(fileId: string) {
  return getApiUrl(`/files/${fileId}/download`);
}
