import { describe, expect, it, vi } from 'vitest';
import { collectPaginatedItems } from './collect-paginated-items';

describe('collectPaginatedItems', () => {
  it('continues until the reported total is loaded', async () => {
    const loadPage = vi
      .fn()
      .mockResolvedValueOnce({ items: [1, 2], total: 3 })
      .mockResolvedValueOnce({ items: [3], total: 3 });

    await expect(collectPaginatedItems(loadPage, 2)).resolves.toEqual([1, 2, 3]);
    expect(loadPage).toHaveBeenNthCalledWith(1, 1, 2);
    expect(loadPage).toHaveBeenNthCalledWith(2, 2, 2);
  });

  it('stops safely when a backend returns an empty page before total', async () => {
    const loadPage = vi.fn().mockResolvedValue({ items: [], total: 10 });

    await expect(collectPaginatedItems(loadPage)).resolves.toEqual([]);
    expect(loadPage).toHaveBeenCalledTimes(1);
  });
});
