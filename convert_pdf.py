from markdown_pdf import Section, MarkdownPdf

files = ["HLD.md", "LLD.md", "Technical_Documentation.md"]
for file in files:
    try:
        pdf = MarkdownPdf(toc_level=2)
        with open(file, "r") as f:
            pdf.add_section(Section(f.read(), toc=False))
        output = file.replace(".md", ".pdf")
        pdf.save(output)
        print(f"Generated {output}")
    except Exception as e:
        print(f"Failed to convert {file}: {e}")
