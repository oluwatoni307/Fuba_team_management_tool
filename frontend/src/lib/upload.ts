import { api } from '../api'

interface Target { storage_key: string; method: 'PUT'; url: string }
export interface UploadedArtifact { id: string; file_name: string; file_type: string; size: number }

function send(target: Target, file: File, onProgress: (pct: number) => void): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open(target.method, target.url)
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100)) }
    xhr.onload = () => (xhr.status < 300 ? resolve() : reject(new Error(xhr.status === 413 ? 'That file is too large' : 'Upload failed')))
    xhr.onerror = () => reject(new Error('Upload failed. Check your connection.'))
    xhr.send(file)
  })
}

/** Ask for a signed link, send the file straight to storage, then record it. */
export async function uploadFile(
  occId: string,
  file: File,
  onProgress: (pct: number) => void,
): Promise<UploadedArtifact> {
  const target = await api.post<Target>(`/occurrences/${occId}/artifacts/upload-url`, { file_name: file.name, size: file.size })
  await send(target, file, onProgress)
  return api.post<UploadedArtifact>(`/occurrences/${occId}/artifacts`, {
    storage_key: target.storage_key, file_name: file.name, file_type: file.type || 'application/octet-stream',
  })
}
