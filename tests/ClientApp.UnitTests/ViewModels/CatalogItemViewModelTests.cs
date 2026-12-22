using ClientApp.UnitTests.Mocks;
using CommunityToolkit.Mvvm.Messaging;
using eShop.ClientApp.Messages;
using eShop.ClientApp.Models.Catalog;
using eShop.ClientApp.Services.Identity;
using eShop.ClientApp.Services.Wishlist;

namespace ClientApp.UnitTests.ViewModels;

[TestClass]
public class CatalogItemViewModelTests
{
    private readonly INavigationService _navigationService;
    private readonly IAppEnvironmentService _appEnvironmentService;
    private readonly IWishlistService _wishlistService;

    public CatalogItemViewModelTests()
    {
        _navigationService = new MockNavigationService();
        _wishlistService = new WishlistService(new MockSettingsService());
        var mockCatalogService = new CatalogMockService();
        var mockOrderService = new OrderMockService();
        var mockIdentityService = new IdentityMockService();
        var mockBasketService = new BasketMockService();

        _appEnvironmentService =
            new AppEnvironmentService(
                mockBasketService, mockBasketService,
                mockCatalogService, mockCatalogService,
                mockOrderService, mockOrderService,
                mockIdentityService, mockIdentityService);

        _appEnvironmentService.UpdateDependencies(true);
    }

    [TestMethod]
    public void AddCatalogItemCommandIsNotNullTest()
    {
        var CatalogItemViewModel = new CatalogItemViewModel(_appEnvironmentService, _wishlistService, _navigationService);
        Assert.IsNotNull(CatalogItemViewModel.AddCatalogItemCommand);
    }
    
    [TestMethod]
    public async Task AddCatalogItemCommandSendsAddProductMessageTest()
    {
        bool messageReceived = false;

        var catalogItemViewModel = new CatalogItemViewModel(_appEnvironmentService, _wishlistService, _navigationService);

        catalogItemViewModel.CatalogItem = new CatalogItem {Id = 123, Name = "test", Price = 1.23m,};
        
        WeakReferenceMessenger.Default
            .Register<CatalogItemViewModelTests, ProductCountChangedMessage>(
                this,
                (_, message) =>
                {
                    messageReceived = true;
                });
        
        await catalogItemViewModel.AddCatalogItemCommand.ExecuteUntilComplete();

        Assert.IsTrue(messageReceived);
    }


    [TestMethod]
    public async Task ToggleWishlistCommandAddsAndRemovesCatalogItemTest()
    {
        var catalogItemViewModel = new CatalogItemViewModel(_appEnvironmentService, _wishlistService, _navigationService)
        {
            CatalogItem = new CatalogItem { Id = 123, Name = "test", Price = 1.23m }
        };

        await catalogItemViewModel.ToggleWishlistCommand.ExecuteUntilComplete();

        Assert.IsTrue(catalogItemViewModel.IsInWishlist);
        Assert.IsTrue(_wishlistService.Contains(123));

        await catalogItemViewModel.ToggleWishlistCommand.ExecuteUntilComplete();

        Assert.IsFalse(catalogItemViewModel.IsInWishlist);
        Assert.IsFalse(_wishlistService.Contains(123));
    }

    [TestMethod]
    public void ApplyQueryAttributesRestoresWishlistStateTest()
    {
        _wishlistService.Add(456);
        var catalogItemViewModel = new CatalogItemViewModel(_appEnvironmentService, _wishlistService, _navigationService);

        catalogItemViewModel.ApplyQueryAttributes(new Dictionary<string, object>
        {
            ["CatalogItem"] = new CatalogItem { Id = 456, Name = "saved item", Price = 2.34m }
        });

        Assert.IsTrue(catalogItemViewModel.IsInWishlist);
        Assert.AreEqual("REMOVE FROM WISHLIST", catalogItemViewModel.WishlistButtonText);
    }

}
