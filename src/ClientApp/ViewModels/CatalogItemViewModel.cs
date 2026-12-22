using CommunityToolkit.Mvvm.Messaging;
using eShop.ClientApp.Messages;
using eShop.ClientApp.Models.Basket;
using eShop.ClientApp.Models.Catalog;
using eShop.ClientApp.Services;
using eShop.ClientApp.Services.AppEnvironment;
using eShop.ClientApp.Services.Wishlist;
using eShop.ClientApp.ViewModels.Base;

namespace eShop.ClientApp.ViewModels;

public partial class CatalogItemViewModel : ViewModelBase
{
    private readonly IAppEnvironmentService _appEnvironmentService;
    private readonly IWishlistService _wishlistService;

    [ObservableProperty] public partial CatalogItem CatalogItem { get; set; }

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(WishlistButtonText))]
    public partial bool IsInWishlist { get; set; }

    public string WishlistButtonText => IsInWishlist ? "REMOVE FROM WISHLIST" : "SAVE TO WISHLIST";

    public CatalogItemViewModel(
        IAppEnvironmentService appEnvironmentService,
        IWishlistService wishlistService,
        INavigationService navigationService)
        : base(navigationService)
    {
        _appEnvironmentService = appEnvironmentService;
        _wishlistService = wishlistService;
    }

    public override void ApplyQueryAttributes(IDictionary<string, object> query)
    {
        base.ApplyQueryAttributes(query);

        CatalogItem = query.ValueAs<CatalogItem>("CatalogItem");
        IsInWishlist = CatalogItem is not null && _wishlistService.Contains(CatalogItem.Id);
    }

    [RelayCommand]
    private void ToggleWishlist()
    {
        if (CatalogItem is null)
        {
            return;
        }

        if (IsInWishlist)
        {
            _wishlistService.Remove(CatalogItem.Id);
        }
        else
        {
            _wishlistService.Add(CatalogItem.Id);
        }

        IsInWishlist = _wishlistService.Contains(CatalogItem.Id);
    }

    [RelayCommand]
    private async Task AddCatalogItemAsync()
    {
        if (CatalogItem is null)
        {
            return;
        }

        var basket = await _appEnvironmentService.BasketService.GetBasketAsync();
        if (basket is not null)
        {
            basket.AddItemToBasket(
                new BasketItem
                {
                    ProductId = CatalogItem.Id,
                    ProductName = CatalogItem.Name,
                    PictureUrl = CatalogItem.PictureUri,
                    UnitPrice = CatalogItem.Price,
                    Quantity = 1
                });

            var basketUpdate = await _appEnvironmentService.BasketService.UpdateBasketAsync(basket);

            WeakReferenceMessenger.Default
                .Send(new ProductCountChangedMessage(basketUpdate.ItemCount));

            await NavigationService.PopAsync();
        }
    }

    [RelayCommand]
    private async Task DismissAsync()
    {
        await NavigationService.PopAsync();
    }
}
