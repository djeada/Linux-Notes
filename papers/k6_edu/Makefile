# Build with latexmk; `make view` opens the PDF with whatever the platform has.
PDF = main.pdf

.PHONY: all view clean
all: $(PDF)

$(PDF): main.tex references.bib
	latexmk -pdf -interaction=nonstopmode main.tex

view: $(PDF)
	@if command -v xdg-open >/dev/null; then xdg-open $(PDF); \
	elif command -v open >/dev/null; then open $(PDF); \
	else echo "open $(PDF) yourself"; fi

clean:
	latexmk -C
