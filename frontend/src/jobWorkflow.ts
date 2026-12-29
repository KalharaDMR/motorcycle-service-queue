import type { JobStatus } from "./reception";

export const transitions: Record<JobStatus, JobStatus[]> = {
  waiting: ["in_service"],
  in_service: ["delayed", "ready"],
  delayed: ["in_service"],
  ready: ["collected"],
  collected: [],
};

export const jobLabels: Record<JobStatus, string> = {
  waiting: "Waiting", in_service: "In service", delayed: "Delayed", ready: "Ready", collected: "Collected",
};

function parts(value: Date, zone: string): Record<string, string> {
  return Object.fromEntries(new Intl.DateTimeFormat("en-GB", {
    timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(value).map((part) => [part.type, part.value]));
}

export function toZonedInput(value: string | null, zone: string): string {
  if (!value) return "";
  const p = parts(new Date(value), zone);
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
}

export function fromZonedInput(value: string, zone: string): string {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value)) throw new Error("Enter a valid collection time.");
  const target = Date.parse(value + "Z");
  if (!Number.isFinite(target)) throw new Error("Enter a valid collection time.");
  let guess = target;
  for (let i = 0; i < 4; i++) {
    const p = parts(new Date(guess), zone);
    const represented = Date.parse(`${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}Z`);
    guess += target - represented;
  }
  const result = new Date(guess);
  if (toZonedInput(result.toISOString(), zone) !== value) throw new Error("This local time does not exist in the center's time zone.");
  return result.toISOString();
}