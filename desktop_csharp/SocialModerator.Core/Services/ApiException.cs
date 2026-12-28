using System.Net;

namespace SocialModerator.Core.Services;

/// <summary>Ошибка с понятным пользователю текстом.</summary>
public class ApiException(string message, Exception? inner = null, HttpStatusCode? status = null)
    : Exception(message, inner)
{
    public HttpStatusCode? Status { get; } = status;
}
