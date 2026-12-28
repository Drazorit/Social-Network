using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

public class LogsViewModel : ListViewModel<LogEntry>
{
    private string _info = "";

    /// <param name="pickFile">Спрашивает путь для сохранения; null — пользователь отменил.</param>
    /// <param name="export">Записывает PDF по указанному пути.</param>
    public LogsViewModel(ApiClient api, Func<string?> pickFile,
                         Action<string, IReadOnlyList<LogEntry>> export) : base(api) =>
        ExportCommand = new AsyncCommand(() => RunAsync(async () =>
        {
            Info = "";
            var entries = await Api.GetAllLogsAsync(From, To);
            if (entries.Count == 0)
            {
                Error = "За выбранный период записей нет.";
                return;
            }
            var path = pickFile();
            if (path is null) return;
            try
            {
                export(path, entries);
                Info = $"Сохранено записей: {entries.Count}. Файл: {path}";
            }
            catch (Exception error)
            {
                Error = $"Не удалось сохранить PDF: {error.Message}";
            }
        }));

    public DateTime? From { get; set; }
    public DateTime? To { get; set; }
    public string Info { get => _info; private set => Set(ref _info, value); }
    public AsyncCommand ExportCommand { get; }

    protected override Task<Page<LogEntry>> FetchAsync(int page, string search) => Api.GetLogsAsync(page, From, To);
}
