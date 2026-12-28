using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

public class LoginViewModel : ViewModelBase
{
    private string _serverUrl = "http://127.0.0.1:8000";
    private string _username = "";
    private string _error = "";

    public LoginViewModel() => LoginCommand = new AsyncCommand(LoginAsync);

    public string ServerUrl { get => _serverUrl; set => Set(ref _serverUrl, value); }
    public string Username { get => _username; set => Set(ref _username, value); }
    public string Password { get; set; } = "";
    public string Error { get => _error; private set => Set(ref _error, value); }

    public AsyncCommand LoginCommand { get; }

    public event Action<ApiClient, User>? LoggedIn;

    private async Task LoginAsync()
    {
        Error = "";
        if (string.IsNullOrWhiteSpace(ServerUrl) || string.IsNullOrWhiteSpace(Username) || Password.Length == 0)
        {
            Error = "Заполните все поля.";
            return;
        }

        ApiClient? api = null;
        try
        {
            api = new ApiClient(ServerUrl);
            var user = await api.LoginAsync(Username.Trim(), Password);
            LoggedIn?.Invoke(api, user);
        }
        catch (ApiException error)
        {
            api?.Dispose();
            Error = error.Message;
        }
    }
}
