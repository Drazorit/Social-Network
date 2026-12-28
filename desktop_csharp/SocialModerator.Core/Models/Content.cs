namespace SocialModerator.Core.Models;

public record Page<T>(int Count, string? Next, string? Previous, List<T> Results);

public record Author(int Id, string Username);

public record Post(int Id, Author Author, string Text, string? Image, string Status, string StatusDisplay,
                   DateTimeOffset CreatedAt, int LikesCount, int CommentsCount, double? Rating);

public record Comment(int Id, int Post, Author Author, string Text, DateTimeOffset CreatedAt);

public record LogEntry(int Id, string? Moderator, string Action, string ObjectType, long ObjectId,
                       string ObjectText, DateTimeOffset CreatedAt);

public record Totals(int Users, int Posts, int Comments, int Likes);

public record DayActivity(DateOnly Date, int Posts, int Comments, int Likes);

public record Stats(Totals Totals, List<DayActivity> Daily);
