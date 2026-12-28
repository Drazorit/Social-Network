using SocialModerator.Core.Models;
using SocialModerator.Core.Services;

namespace SocialModerator.Core.ViewModels;

public class UsersViewModel(ApiClient api) : ListViewModel<User>(api)
{
    protected override Task<Page<User>> FetchAsync(int page, string search) => Api.GetUsersAsync(page, search);
}
