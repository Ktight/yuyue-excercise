export interface PaginatedItems<T> {
  items: T[];
  total: number;
}

/** Load every page for bounded form options without silently truncating at 20/100 rows. */
export async function collectPaginatedItems<T>(
  loadPage: (page: number, pageSize: number) => Promise<PaginatedItems<T>>,
  pageSize = 100,
): Promise<T[]> {
  const items: T[] = [];
  let page = 1;

  while (true) {
    const result = await loadPage(page, pageSize);
    items.push(...result.items);
    if (result.items.length === 0 || items.length >= result.total) break;
    page += 1;
  }

  return items;
}
