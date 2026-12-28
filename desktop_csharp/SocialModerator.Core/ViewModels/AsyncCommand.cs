using System.Windows.Input;

namespace SocialModerator.Core.ViewModels;

/// <summary>Асинхронная команда: пока выполняется, кнопка неактивна.</summary>
public class AsyncCommand(Func<Task> action) : ICommand
{
    private bool _running;

    public event EventHandler? CanExecuteChanged;

    public bool CanExecute(object? parameter) => !_running;

    public async void Execute(object? parameter) => await ExecuteAsync();

    public async Task ExecuteAsync()
    {
        if (_running) return;
        SetRunning(true);
        try { await action(); }
        finally { SetRunning(false); }
    }

    private void SetRunning(bool value)
    {
        _running = value;
        CanExecuteChanged?.Invoke(this, EventArgs.Empty);
    }
}
