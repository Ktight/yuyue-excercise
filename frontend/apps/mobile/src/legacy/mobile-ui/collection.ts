export function findOrFirst<T>(
  items: readonly T[],
  predicate: (item: T) => boolean,
  resourceName: string,
): T {
  const item = items.find(predicate) ?? items[0];
  if (item === undefined) {
    throw new Error(`${resourceName}_NOT_AVAILABLE`);
  }
  return item;
}

export function itemAt<T>(items: readonly T[], index: number, resourceName: string): T {
  const item = items[index];
  if (item === undefined) {
    throw new Error(`${resourceName}_NOT_AVAILABLE`);
  }
  return item;
}
