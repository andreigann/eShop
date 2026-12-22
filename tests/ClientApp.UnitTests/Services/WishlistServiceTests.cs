using ClientApp.UnitTests.Mocks;
using eShop.ClientApp.Services.Wishlist;

namespace ClientApp.UnitTests.Services;

[TestClass]
public class WishlistServiceTests
{
    [TestMethod]
    public void AddPersistsItemId()
    {
        var settings = new MockSettingsService();
        var service = new WishlistService(settings);

        service.Add(42);

        CollectionAssert.AreEqual(new[] { 42 }, service.GetSavedItemIds().ToArray());
    }

    [TestMethod]
    public void AddDoesNotCreateDuplicateIds()
    {
        var settings = new MockSettingsService();
        var service = new WishlistService(settings);

        service.Add(42);
        service.Add(42);

        CollectionAssert.AreEqual(new[] { 42 }, service.GetSavedItemIds().ToArray());
    }

    [TestMethod]
    public void SavedItemsAreAvailableAfterServiceRecreation()
    {
        var settings = new MockSettingsService();
        var firstService = new WishlistService(settings);
        firstService.Add(7);
        firstService.Add(3);

        var secondService = new WishlistService(settings);

        CollectionAssert.AreEqual(new[] { 3, 7 }, secondService.GetSavedItemIds().ToArray());
    }

    [TestMethod]
    public void RemoveDeletesOnlyTheRequestedItem()
    {
        var service = new WishlistService(new MockSettingsService());
        service.Add(3);
        service.Add(7);

        service.Remove(3);

        CollectionAssert.AreEqual(new[] { 7 }, service.GetSavedItemIds().ToArray());
    }

    [TestMethod]
    public void InvalidPersistedJsonIsRecoveredAsAnEmptyWishlist()
    {
        var settings = new MockSettingsService { WishlistItemIdsJson = "not-json" };
        var service = new WishlistService(settings);

        Assert.IsEmpty(service.GetSavedItemIds());
        Assert.AreEqual("[]", settings.WishlistItemIdsJson);
    }

    [TestMethod]
    public void AddRejectsNonPositiveIds()
    {
        var service = new WishlistService(new MockSettingsService());

        Assert.ThrowsException<ArgumentOutOfRangeException>(() => service.Add(0));
    }
}
