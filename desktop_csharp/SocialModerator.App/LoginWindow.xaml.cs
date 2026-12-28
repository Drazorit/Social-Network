using System.Windows;
using System.Windows.Controls;
using SocialModerator.Core.Models;
using SocialModerator.Core.Services;
using SocialModerator.Core.ViewModels;

namespace SocialModerator.App;

public partial class LoginWindow : Window
{
    private readonly LoginViewModel _viewModel = new();

    public ApiClient? Api { get; private set; }
    public User? User { get; private set; }

    public LoginWindow()
    {
        InitializeComponent();
        DataContext = _viewModel;
        _viewModel.LoggedIn += (api, user) =>
        {
            // Окно могли закрыть, пока шёл запрос
            if (!IsVisible)
            {
                api.Dispose();
                return;
            }
            Api = api;
            User = user;
            DialogResult = true;
        };
    }

    // PasswordBox намеренно не поддерживает привязку, поэтому передаём пароль здесь
    private void OnPasswordChanged(object sender, RoutedEventArgs e) =>
        _viewModel.Password = ((PasswordBox)sender).Password;
}
