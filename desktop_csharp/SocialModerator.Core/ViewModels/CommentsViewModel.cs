using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

public class CommentsViewModel : ListViewModel<Comment>
{
    public CommentsViewModel(ApiClient api, Func<string, bool> confirm) : base(api) =>
        DeleteCommand = new AsyncCommand(() => ChangeSelectedAsync(
            comment => Api.DeleteCommentAsync(comment.Id),
            comment => $"Удалить комментарий №{comment.Id} пользователя {comment.Author.Username}?", confirm));

    public AsyncCommand DeleteCommand { get; }

    protected override Task<Page<Comment>> FetchAsync(int page, string search) => Api.GetCommentsAsync(page, search);
}
