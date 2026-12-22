namespace eShop.ClientApp.Services.Wishlist;

public interface IWishlistService
{
    IReadOnlyCollection<int> GetSavedItemIds();

    bool Contains(int catalogItemId);

    void Add(int catalogItemId);

    void Remove(int catalogItemId);
}
