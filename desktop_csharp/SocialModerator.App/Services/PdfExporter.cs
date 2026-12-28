using MigraDoc.DocumentObjectModel;
using MigraDoc.Rendering;
using SocialModerator.Core.Models;

namespace SocialModerator.App.Services;

/// <summary>Сохраняет журнал модерации в PDF (A4, альбомная ориентация).</summary>
public static class PdfExporter
{
    private const int MaxTextLength = 300;

    public static void Export(string path, IReadOnlyList<LogEntry> entries)
    {
        var document = new Document();
        document.Styles[StyleNames.Normal]!.Font.Name = "Arial"; // в Arial есть кириллица
        document.Styles[StyleNames.Normal]!.Font.Size = 9;

        var section = document.AddSection();
        section.PageSetup = document.DefaultPageSetup.Clone();
        section.PageSetup.PageWidth = Unit.FromCentimeter(29.7);
        section.PageSetup.PageHeight = Unit.FromCentimeter(21);
        section.PageSetup.LeftMargin = section.PageSetup.RightMargin = Unit.FromCentimeter(1.5);

        var title = section.AddParagraph("Журнал модерации Social Network");
        title.Format.Font.Size = 14;
        title.Format.Font.Bold = true;
        section.AddParagraph($"Сформирован {DateTime.Now:dd.MM.yyyy HH:mm}. Записей: {entries.Count}.")
               .Format.SpaceAfter = Unit.FromCentimeter(0.4);

        var table = section.AddTable();
        table.Borders.Width = 0.5;
        foreach (var width in new[] { 3.2, 3.0, 3.0, 2.0, 1.5, 14.0 })
            table.AddColumn(Unit.FromCentimeter(width));

        var header = table.AddRow();
        header.HeadingFormat = true; // шапка повторяется на каждой странице
        header.Format.Font.Bold = true;
        Fill(header, "Когда (UTC)", "Модератор", "Действие", "Тип", "ID", "Текст");

        foreach (var entry in entries)
        {
            var text = entry.ObjectText.Length > MaxTextLength
                ? entry.ObjectText[..MaxTextLength] + "…"
                : entry.ObjectText;
            Fill(table.AddRow(), entry.CreatedAt.ToString("dd.MM.yyyy HH:mm"), entry.Moderator ?? "—",
                 entry.Action, entry.ObjectType, entry.ObjectId.ToString(), text);
        }

        var renderer = new PdfDocumentRenderer { Document = document };
        renderer.RenderDocument();
        renderer.PdfDocument.Save(path);
    }

    private static void Fill(MigraDoc.DocumentObjectModel.Tables.Row row, params string[] values)
    {
        for (var i = 0; i < values.Length; i++)
            row.Cells[i].AddParagraph(values[i]);
    }
}
