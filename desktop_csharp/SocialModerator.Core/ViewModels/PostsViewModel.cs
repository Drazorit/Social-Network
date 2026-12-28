using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

public record StatusOption(string Value, string Title);

public class PostsViewModel : ListViewModel<Post>
{
    public PostsViewModel(ApiClient api, Func<string, bool> confirm) : base(api)
    {
        DeleteCommand = new AsyncCommand(() => ChangeSelectedAsync(
            post => Api.DeletePostAsync(post.Id),
            post => $"Удалить публикацию №{post.Id} пользователя {post.Author.Username}?", confirm));
        ApproveCommand = new AsyncCommand(() => ChangeSelectedAsync(
            post => Api.SetPostStatusAsync(post.Id, "approved"), null, confirm));
        RejectCommand = new AsyncCommand(() => ChangeSelectedAsync(
            post => Api.SetPostStatusAsync(post.Id, "rejected"), null, confirm));
    }

    public StatusOption[] Statuses { get; } =
    [
        new("", "Все"), new("pending", "На проверке"), new("approved", "Одобрено"), new("rejected", "Отклонено")
    ];

    public string Status { get; set; } = "";

    public AsyncCommand DeleteCommand { get; }
    public AsyncCommand ApproveCommand { get; }
    public AsyncCommand RejectCommand { get; }

    protected override Task<Page<Post>> FetchAsync(int page, string search) => Api.GetPostsAsync(page, search, Status);
}
