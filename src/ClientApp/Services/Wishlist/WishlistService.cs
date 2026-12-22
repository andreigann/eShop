using System.Text.Json;
using eShop.ClientApp.Services.Settings;

namespace eShop.ClientApp.Services.Wishlist;

public sealed class WishlistService(ISettingsService settingsService) : IWishlistService
{
    private const string EmptyWishlist = "[]";

    public IReadOnlyCollection<int> GetSavedItemIds()
    {
        return ReadItemIds().OrderBy(id => id).ToArray();
    }

    public bool Contains(int catalogItemId)
    {
        return catalogItemId > 0 && ReadItemIds().Contains(catalogItemId);
    }

    public void Add(int catalogItemId)
    {
        ValidateId(catalogItemId);

        var itemIds = ReadItemIds();
        if (itemIds.Add(catalogItemId))
        {
            Save(itemIds);
        }
    }

    public void Remove(int catalogItemId)
    {
        ValidateId(catalogItemId);

        var itemIds = ReadItemIds();
        if (itemIds.Remove(catalogItemId))
        {
            Save(itemIds);
        }
    }

    private HashSet<int> ReadItemIds()
    {
        var serializedIds = settingsService.WishlistItemIdsJson;
        if (string.IsNullOrWhiteSpace(serializedIds))
        {
            return new HashSet<int>();
        }

        try
        {
            var itemIds = JsonSerializer.Deserialize<HashSet<int>>(serializedIds) ?? new HashSet<int>();
            return itemIds.Where(id => id > 0).ToHashSet();
        }
        catch (JsonException)
        {
            // Recover from invalid local preference data instead of preventing the app from opening.
            settingsService.WishlistItemIdsJson = EmptyWishlist;
            return new HashSet<int>();
        }
    }

    private void Save(HashSet<int> itemIds)
    {
        settingsService.WishlistItemIdsJson = JsonSerializer.Serialize(itemIds.OrderBy(id => id));
    }

    private static void ValidateId(int catalogItemId)
    {
        if (catalogItemId <= 0)
        {
            throw new ArgumentOutOfRangeException(nameof(catalogItemId), "Catalog item IDs must be positive.");
        }
    }
}
