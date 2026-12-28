namespace SocialModerator.Core.Models;

public record User(int Id, string Username, string Email, bool IsStaff, DateTimeOffset DateJoined, string? Avatar);

public record LoginResult(string Token, User User);
