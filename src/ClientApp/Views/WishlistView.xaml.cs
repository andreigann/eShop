namespace eShop.ClientApp.Views;

public partial class WishlistView
{
    public WishlistView(WishlistViewModel viewModel)
    {
        BindingContext = viewModel;
        InitializeComponent();
    }
}
