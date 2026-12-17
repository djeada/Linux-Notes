# Build with latexmk; `make view` opens the PDF with whatever the platform has.
PDF = unix-linux-ai.pdf
EXT = unix-linux-ai-ext.pdf

.PHONY: all ext view clean
all: $(PDF) $(EXT)

$(PDF): unix-linux-ai.tex references.bib
	latexmk -pdf -interaction=nonstopmode unix-linux-ai.tex

$(EXT): unix-linux-ai-ext.tex references-ext.bib
	latexmk -pdf -interaction=nonstopmode unix-linux-ai-ext.tex

ext: $(EXT)

view: $(PDF)
	@if command -v xdg-open >/dev/null; then xdg-open $(PDF); \
	elif command -v open >/dev/null; then open $(PDF); \
	else echo "open $(PDF) yourself"; fi

clean:
	latexmk -C
