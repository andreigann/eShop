using eShop.ClientApp.Models.Catalog;
using eShop.ClientApp.Services;
using eShop.ClientApp.Services.AppEnvironment;
using eShop.ClientApp.Services.Wishlist;
using eShop.ClientApp.ViewModels.Base;

namespace eShop.ClientApp.ViewModels;

public partial class WishlistViewModel : ViewModelBase
{
    private readonly IAppEnvironmentService _appEnvironmentService;
    private readonly IWishlistService _wishlistService;
    private readonly ObservableCollectionEx<CatalogItem> _items = new();

    [ObservableProperty]
    public partial CatalogItem? SelectedItem { get; set; }

    public IReadOnlyList<CatalogItem> Items => _items;

    public WishlistViewModel(
        IAppEnvironmentService appEnvironmentService,
        IWishlistService wishlistService,
        INavigationService navigationService)
        : base(navigationService)
    {
        _appEnvironmentService = appEnvironmentService;
        _wishlistService = wishlistService;
    }

    public override async Task InitializeAsync()
    {
        await IsBusyFor(async () =>
        {
            var savedIds = _wishlistService.GetSavedItemIds().ToHashSet();
            if (savedIds.Count == 0)
            {
                _items.ReloadData(Array.Empty<CatalogItem>());
                return;
            }

            var catalogItems = await _appEnvironmentService.CatalogService.GetCatalogAsync();
            _items.ReloadData(catalogItems.Where(item => savedIds.Contains(item.Id)).ToArray());
        });
    }

    [RelayCommand]
    private async Task ViewCatalogItemAsync(CatalogItem? catalogItem)
    {
        SelectedItem = null;

        if (catalogItem is null)
        {
            return;
        }

        await NavigationService.NavigateToAsync(
            "ViewCatalogItem",
            new Dictionary<string, object> { ["CatalogItem"] = catalogItem });
    }
}
