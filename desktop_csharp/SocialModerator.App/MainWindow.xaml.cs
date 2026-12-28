using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;
using SocialModerator.App.Services;
using SocialModerator.Core.Models;
using SocialModerator.Core.Services;
using SocialModerator.Core.ViewModels;

namespace SocialModerator.App;

public partial class MainWindow : Window
{
    public bool LogoutRequested { get; private set; }

    public MainWindow(ApiClient api, User user)
    {
        InitializeComponent();
        UserText.Text = $"Вы вошли как {user.Username}";

        UsersTab.DataContext = new UsersViewModel(api);
        PostsTab.DataContext = new PostsViewModel(api, Confirm);
        CommentsTab.DataContext = new CommentsViewModel(api, Confirm);
        StatsTab.DataContext = new StatsViewModel(api);
        LogsTab.DataContext = new LogsViewModel(api, PickPdfFile, PdfExporter.Export);

        Loaded += async (_, _) => await ((UsersViewModel)UsersTab.DataContext).ReloadAsync();
    }

    // При открытии вкладки данные загружаются заново
    private async void OnTabChanged(object sender, SelectionChangedEventArgs e)
    {
        // Событие всплывает и от таблиц внутри вкладок — их пропускаем
        if (e.OriginalSource != Tabs) return;
        if (Tabs.SelectedContent is FrameworkElement { DataContext: TabViewModel tab })
            await tab.ReloadAsync();
    }

    private bool Confirm(string question) =>
        MessageBox.Show(this, question, "Подтверждение", MessageBoxButton.YesNo,
            MessageBoxImage.Warning, MessageBoxResult.No) == MessageBoxResult.Yes;

    private string? PickPdfFile()
    {
        var dialog = new SaveFileDialog
        {
            Filter = "PDF (*.pdf)|*.pdf",
            FileName = $"moderation_log_{DateTime.Now:yyyy-MM-dd}.pdf"
        };
        return dialog.ShowDialog(this) == true ? dialog.FileName : null;
    }

    private void OnLogout(object sender, RoutedEventArgs e)
    {
        LogoutRequested = true;
        Close();
    }
}
