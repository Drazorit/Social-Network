using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

public class StatsViewModel : TabViewModel
{
    private string _summary = "";

    public StatsViewModel(ApiClient api) : base(api) => RefreshCommand = new AsyncCommand(ReloadAsync);

    public string Summary { get => _summary; private set => Set(ref _summary, value); }
    public IReadOnlyList<DayActivity> Daily { get; private set; } = [];
    public AsyncCommand RefreshCommand { get; }

    /// <summary>Данные обновились: окно перерисовывает график.</summary>
    public event Action? Updated;

    public override Task ReloadAsync() => RunAsync(async () =>
    {
        var stats = await Api.GetStatsAsync();
        var t = stats.Totals;
        Summary = $"Пользователи: {t.Users}    Публикации: {t.Posts}    Комментарии: {t.Comments}    Лайки: {t.Likes}";
        Daily = stats.Daily;
        Updated?.Invoke();
    });
}
