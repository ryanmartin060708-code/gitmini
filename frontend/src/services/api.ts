export async function request<T>(
  endpoint: string,
  repo: string,
  body?: unknown,
  method?: string,
): Promise<T> {
  const separator = endpoint.includes("?") ? "&" : "?";
  const connectionMessage =
    "Cannot reach the gitmini backend. Start gitmini serve on port 8000, then refresh.";
  const response = await fetch(
    `/api/${endpoint}${separator}repo=${encodeURIComponent(repo)}`,
    {
      method: method ?? (body === undefined ? "GET" : "POST"),
      headers: {
        "Content-Type": "application/json",
        "X-Gitmini-Client": "dashboard",
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    },
  ).catch(() => {
    throw new Error(connectionMessage);
  });
  const text = await response.text();
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    throw new Error(
      !response.ok
        ? `${connectionMessage} (HTTP ${response.status})`
        : "The gitmini backend returned an invalid response. Check that port 8000 is running gitmini.",
    );
  }
  if (!response.ok)
    throw new Error(
      data?.error?.message ??
        data?.detail ??
        `Request failed (${response.status})`,
    );
  return data && typeof data === "object" && "result" in data
    ? data.result
    : data;
}
