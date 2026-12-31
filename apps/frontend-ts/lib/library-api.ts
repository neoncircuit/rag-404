import { isRecord } from "./api";
import { type ApiResult, FAILED_CONNECTION, request } from "./request";

/** All collections and the one that is open. */
export interface CollectionList {
  current: string;
  collections: string[];
}

/** Installed models and the one in use, which may be missing from the list. */
export interface ModelList {
  current: string;
  /** `tested`: whether it was measured with this app. */
  models: { name: string; size_gb: number; tested: boolean }[];
}

function isString(value: unknown): value is string {
  return typeof value === "string";
}

function readCollections(body: unknown): CollectionList | null {
  if (!isRecord(body) || !isString(body.current)) return null;
  if (!Array.isArray(body.collections) || !body.collections.every(isString)) return null;
  return { current: body.current, collections: body.collections };
}

function readModels(body: unknown): ModelList | null {
  if (!isRecord(body) || !isString(body.current) || !Array.isArray(body.models)) return null;
  const models: ModelList["models"] = [];
  for (const item of body.models as unknown[]) {
    if (!isRecord(item) || !isString(item.name) || typeof item.size_gb !== "number" || typeof item.tested !== "boolean") return null;
    models.push({ name: item.name, size_gb: item.size_gb, tested: item.tested });
  }
  return { current: body.current, models };
}

function named(method: "POST" | "PUT", name: string): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) };
}

/** Read the collections. */
export function listCollections(): Promise<ApiResult<CollectionList>> {
  return request("/api/collections", {}, readCollections, FAILED_CONNECTION);
}

/** Create an empty collection, without opening it. */
export function createCollection(name: string): Promise<ApiResult<CollectionList>> {
  return request("/api/collections", named("POST", name), readCollections, FAILED_CONNECTION);
}

/** Open another collection. */
export function openCollection(name: string): Promise<ApiResult<CollectionList>> {
  return request("/api/collections/current", named("PUT", name), readCollections, FAILED_CONNECTION);
}

/** Delete a collection with its documents. */
export function deleteCollection(name: string): Promise<ApiResult<true>> {
  return request(`/api/collections/${encodeURIComponent(name)}`, { method: "DELETE" }, () => true as const, FAILED_CONNECTION);
}

/** Read the models that can answer. */
export function listModels(): Promise<ApiResult<ModelList>> {
  return request("/api/models", {}, readModels, FAILED_CONNECTION);
}

/** Use another installed model. */
export function switchModel(name: string): Promise<ApiResult<string>> {
  return request("/api/models/current", named("PUT", name), (body) => (isRecord(body) && isString(body.current) ? body.current : null), FAILED_CONNECTION);
}
