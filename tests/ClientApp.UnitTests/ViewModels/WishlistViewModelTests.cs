using ClientApp.UnitTests.Mocks;
using eShop.ClientApp.Services.Identity;
using eShop.ClientApp.Services.Wishlist;

namespace ClientApp.UnitTests.ViewModels;

[TestClass]
public class WishlistViewModelTests
{
    private readonly IAppEnvironmentService _appEnvironmentService;
    private readonly IWishlistService _wishlistService;

    public WishlistViewModelTests()
    {
        var mockBasketService = new BasketMockService();
        var mockCatalogService = new CatalogMockService();
        var mockOrderService = new OrderMockService();
        var mockIdentityService = new IdentityMockService();

        _appEnvironmentService = new AppEnvironmentService(
            mockBasketService, mockBasketService,
            mockCatalogService, mockCatalogService,
            mockOrderService, mockOrderService,
            mockIdentityService, mockIdentityService);
        _appEnvironmentService.UpdateDependencies(true);

        _wishlistService = new WishlistService(new MockSettingsService());
    }

    [TestMethod]
    public async Task InitializeLoadsOnlySavedCatalogItems()
    {
        var catalogItems = (await _appEnvironmentService.CatalogService.GetCatalogAsync()).ToArray();
        _wishlistService.Add(catalogItems[1].Id);
        _wishlistService.Add(catalogItems[3].Id);

        var viewModel = new WishlistViewModel(
            _appEnvironmentService,
            _wishlistService,
            new MockNavigationService());

        await viewModel.InitializeAsync();

        CollectionAssert.AreEquivalent(
            new[] { catalogItems[1].Id, catalogItems[3].Id },
            viewModel.Items.Select(item => item.Id).ToArray());
    }

    [TestMethod]
    public async Task InitializeShowsEmptyCollectionWhenNoItemsAreSaved()
    {
        var viewModel = new WishlistViewModel(
            _appEnvironmentService,
            _wishlistService,
            new MockNavigationService());

        await viewModel.InitializeAsync();

        Assert.IsEmpty(viewModel.Items);
    }

    [TestMethod]
    public void ViewCatalogItemCommandIsRegistered()
    {
        var viewModel = new WishlistViewModel(
            _appEnvironmentService,
            _wishlistService,
            new MockNavigationService());

        Assert.IsNotNull(viewModel.ViewCatalogItemCommand);
    }
}
