using System.Collections.ObjectModel;
using System.Net;
using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

/// <summary>Таблица с поиском и постраничной загрузкой.</summary>
public abstract class ListViewModel<T> : TabViewModel where T : class
{
    private T? _selected;
    private int _page = 1, _total;
    private bool _hasPrevious, _hasNext;
    private string _appliedSearch = "";

    protected ListViewModel(ApiClient api) : base(api)
    {
        SearchCommand = new AsyncCommand(SearchAsync);
        PreviousCommand = new AsyncCommand(() => _hasPrevious ? GoAsync(_page - 1) : Task.CompletedTask);
        NextCommand = new AsyncCommand(() => _hasNext ? GoAsync(_page + 1) : Task.CompletedTask);
    }

    public ObservableCollection<T> Items { get; } = [];
    public T? Selected { get => _selected; set => Set(ref _selected, value); }
    public string Search { get; set; } = "";
    public string PageText { get; private set; } = "";

    public AsyncCommand SearchCommand { get; }
    public AsyncCommand PreviousCommand { get; }
    public AsyncCommand NextCommand { get; }

    protected abstract Task<Page<T>> FetchAsync(int page, string search);

    public override Task ReloadAsync() => GoAsync(_page);

    public Task SearchAsync()
    {
        _appliedSearch = Search;
        return GoAsync(1);
    }

    private Task GoAsync(int page) => RunAsync(() => LoadAsync(page));

    protected async Task LoadAsync(int page)
    {
        Page<T> data;
        try
        {
            data = await FetchAsync(page, _appliedSearch);
        }
        catch (ApiException error) when (error.Status == HttpStatusCode.NotFound && page > 1)
        {
            // Последнюю запись на странице удалили: показываем первую страницу
            page = 1;
            data = await FetchAsync(page, _appliedSearch);
        }

        Items.Clear();
        foreach (var item in data.Results) Items.Add(item);
        (_page, _total) = (page, data.Count);
        _hasPrevious = data.Previous != null;
        _hasNext = data.Next != null;
        PageText = $"Страница {_page}, всего записей: {_total}";
        Notify(nameof(PageText));
    }

    /// <summary>Действие над выбранной строкой с подтверждением и обновлением таблицы.</summary>
    protected Task ChangeSelectedAsync(Func<T, Task> change, Func<T, string>? question, Func<string, bool> confirm) =>
        RunAsync(async () =>
        {
            var item = Selected;
            if (item is null)
            {
                Error = "Сначала выберите строку.";
                return;
            }
            if (question != null && !confirm(question(item))) return;

            try { await change(item); }
            catch (ApiException error) when (error.Status == HttpStatusCode.NotFound)
            {
                await LoadAsync(_page);
                throw;
            }
            await LoadAsync(_page);
        });
}
