using System.Windows;

namespace SocialModerator.App;

public partial class App : Application
{
    private void OnStartup(object sender, StartupEventArgs e)
    {
        // Непредвиденная ошибка показывается сообщением, а не закрывает программу
        DispatcherUnhandledException += (_, args) =>
        {
            MessageBox.Show(args.Exception.Message, "Ошибка", MessageBoxButton.OK, MessageBoxImage.Error);
            args.Handled = true;
        };
        ShowLogin();
    }

    /// <summary>Окно входа, затем главное окно. После «Выйти» — снова вход.</summary>
    private void ShowLogin()
    {
        var login = new LoginWindow();
        if (login.ShowDialog() != true)
        {
            Shutdown();
            return;
        }

        var api = login.Api!;
        var main = new MainWindow(api, login.User!);
        main.Closed += (_, _) =>
        {
            api.Dispose();
            if (main.LogoutRequested) ShowLogin();
            else Shutdown();
        };
        main.Show();
    }
}
