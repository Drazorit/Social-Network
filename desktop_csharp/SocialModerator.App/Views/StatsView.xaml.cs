using System.Windows.Controls;
using LiveChartsCore;
using LiveChartsCore.SkiaSharpView;
using SocialModerator.Core.ViewModels;

namespace SocialModerator.App.Views;

public partial class StatsView : UserControl
{
    public StatsView()
    {
        InitializeComponent();
        DataContextChanged += (_, _) =>
        {
            if (DataContext is StatsViewModel viewModel)
                viewModel.Updated += () => Draw(viewModel);
        };
    }

    // График строится здесь, чтобы библиотека Core не зависела от LiveCharts
    private void Draw(StatsViewModel viewModel)
    {
        var days = viewModel.Daily;
        Chart.XAxes = new[] { new Axis { Labels = days.Select(d => d.Date.ToString("dd.MM")).ToArray() } };
        Chart.YAxes = new[] { new Axis { MinLimit = 0, MinStep = 1 } };
        Chart.Series = new ISeries[]
        {
            new LineSeries<int> { Name = "Публикации", Values = days.Select(d => d.Posts).ToArray() },
            new LineSeries<int> { Name = "Комментарии", Values = days.Select(d => d.Comments).ToArray() },
            new LineSeries<int> { Name = "Лайки", Values = days.Select(d => d.Likes).ToArray() }
        };
    }
}
