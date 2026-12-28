using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using SocialModerator.Core.Models;

namespace SocialModerator.Core.Services;

/// <summary>Единственное место, где приложение обращается к серверу.</summary>
public class ApiClient : IDisposable
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower
    };

    private readonly HttpClient _http;

    public ApiClient(string serverUrl)
    {
        if (!Uri.TryCreate(serverUrl.Trim().TrimEnd('/') + "/api/", UriKind.Absolute, out var address)
            || (address.Scheme != Uri.UriSchemeHttp && address.Scheme != Uri.UriSchemeHttps))
            throw new ApiException("Неверный адрес сервера. Пример: http://127.0.0.1:8000");

        _http = new HttpClient { BaseAddress = address, Timeout = TimeSpan.FromSeconds(15) };
    }

    /// <summary>Вход. Пускает только модераторов (is_staff).</summary>
    public async Task<User> LoginAsync(string username, string password)
    {
        var result = await SendAsync<LoginResult>(() =>
            _http.PostAsync("auth/login/", Body(new { username, password })),
            badRequest: "Неверный логин или пароль.");

        if (!result.User.IsStaff)
            throw new ApiException("У этой учётной записи нет прав модератора.");

        _http.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Token", result.Token);
        return result.User;
    }

    public Task<Page<User>> GetUsersAsync(int page, string? search = null) =>
        GetAsync<Page<User>>("users/" + Query(("page", page.ToString()), ("search", search)));

    public Task<Page<Post>> GetPostsAsync(int page, string? search = null, string? status = null) =>
        GetAsync<Page<Post>>("posts/" + Query(("page", page.ToString()), ("search", search), ("status", status)));

    public Task<Page<Comment>> GetCommentsAsync(int page, string? search = null) =>
        GetAsync<Page<Comment>>("comments/" + Query(("page", page.ToString()), ("search", search)));

    public Task<Page<LogEntry>> GetLogsAsync(int page, DateTime? from = null, DateTime? to = null) =>
        GetAsync<Page<LogEntry>>("logs/" + Query(("page", page.ToString()), ("date_from", Day(from)), ("date_to", Day(to))));

    /// <summary>Все записи журнала за период (для экспорта).</summary>
    public async Task<List<LogEntry>> GetAllLogsAsync(DateTime? from = null, DateTime? to = null)
    {
        var all = new List<LogEntry>();
        for (var page = 1; ; page++)
        {
            var part = await GetLogsAsync(page, from, to);
            all.AddRange(part.Results);
            if (part.Next is null) return all.DistinctBy(entry => entry.Id).ToList();
        }
    }

    public Task<Stats> GetStatsAsync() => GetAsync<Stats>("stats/");

    public Task DeletePostAsync(int id) => DeleteAsync($"posts/{id}/");

    public Task DeleteCommentAsync(int id) => DeleteAsync($"comments/{id}/");

    public Task<Post> SetPostStatusAsync(int id, string status) =>
        SendAsync<Post>(() => _http.PatchAsync($"posts/{id}/status/", Body(new { status })));

    private Task<T> GetAsync<T>(string path) => SendAsync<T>(() => _http.GetAsync(path));

    private async Task DeleteAsync(string path) =>
        await RequestAsync(() => _http.DeleteAsync(path), response => Task.FromResult(true));

    private static string? Day(DateTime? date) => date?.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);

    private static string Query(params (string Name, string? Value)[] items) =>
        "?" + string.Join("&", items.Where(i => !string.IsNullOrWhiteSpace(i.Value))
                                    .Select(i => $"{i.Name}={Uri.EscapeDataString(i.Value!.Trim())}"));

    // Не PostAsJsonAsync: он не указывает Content-Length, и runserver Django получает пустое тело
    private static StringContent Body(object data) =>
        new(JsonSerializer.Serialize(data, Json), Encoding.UTF8, "application/json");

    private static Task<T> SendAsync<T>(Func<Task<HttpResponseMessage>> request, string? badRequest = null) =>
        RequestAsync(request, async response =>
            await response.Content.ReadFromJsonAsync<T>(Json)
            ?? throw new ApiException("Сервер вернул пустой ответ."), badRequest);

    private static async Task<T> RequestAsync<T>(Func<Task<HttpResponseMessage>> request,
        Func<HttpResponseMessage, Task<T>> read, string? badRequest = null)
    {
        try
        {
            using var response = await request();
            if (!response.IsSuccessStatusCode)
                throw new ApiException(response.StatusCode switch
                {
                    HttpStatusCode.BadRequest when badRequest != null => badRequest,
                    HttpStatusCode.Unauthorized => "Сессия недействительна. Выйдите и войдите заново.",
                    HttpStatusCode.Forbidden => "Недостаточно прав.",
                    HttpStatusCode.NotFound => "Объект не найден: возможно, он уже удалён.",
                    _ => $"Ошибка сервера: {(int)response.StatusCode}."
                }, status: response.StatusCode);

            return await read(response);
        }
        catch (HttpRequestException error)
        {
            throw new ApiException("Нет соединения с сервером. Проверьте, что он запущен.", error);
        }
        catch (TaskCanceledException error)
        {
            throw new ApiException("Сервер не отвечает (истекло время ожидания).", error);
        }
        catch (JsonException error)
        {
            throw new ApiException("Сервер вернул непонятный ответ. Проверьте адрес.", error);
        }
    }

    public void Dispose()
    {
        _http.Dispose();
        GC.SuppressFinalize(this);
    }
}
