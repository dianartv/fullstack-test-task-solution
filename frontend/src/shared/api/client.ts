const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";


export function getApiUrl(path: string) {
  return `${API_BASE_URL}${path}`;
}


export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(getApiUrl(path), { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Не удалось загрузить данные");
  }

  return response.json() as Promise<T>;
}


export async function apiPostForm<T>(path: string, body: FormData): Promise<T> {
  const response = await fetch(getApiUrl(path), {
    method: "POST",
    body,
  });

  if (!response.ok) {
    throw new Error("Не удалось загрузить файл");
  }

  return response.json() as Promise<T>;
}
