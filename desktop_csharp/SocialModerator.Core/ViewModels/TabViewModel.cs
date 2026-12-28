using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

/// <summary>Общее для вкладок: индикатор загрузки и вывод ошибок.</summary>
public abstract class TabViewModel(ApiClient api) : ViewModelBase
{
    private string _error = "";
    private bool _isBusy;

    protected ApiClient Api { get; } = api;

    public string Error { get => _error; protected set => Set(ref _error, value); }
    public bool IsBusy { get => _isBusy; private set => Set(ref _isBusy, value); }

    public abstract Task ReloadAsync();

    /// <summary>Выполняет по одному действию за раз и превращает сбои в сообщения.</summary>
    protected async Task RunAsync(Func<Task> action)
    {
        if (IsBusy) return;
        IsBusy = true;
        Error = "";
        try { await action(); }
        catch (ApiException error) { Error = error.Message; }
        finally { IsBusy = false; }
    }
}
