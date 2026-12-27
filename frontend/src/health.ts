export async function getHealth(signal?: AbortSignal): Promise<void> {
  const response = await fetch("/api/v1/health", { signal });
  if (!response.ok) throw new Error("API unavailable");
  const body: { status?: string } = await response.json();
  if (body.status !== "ok") throw new Error("Unexpected API response");
}