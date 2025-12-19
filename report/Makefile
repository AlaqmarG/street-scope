all: writeup.pdf

writeup.pdf: writeup.tex
	pdflatex writeup.tex
	# bibtex writeup # Uncomment if/when bibliography is added
	pdflatex writeup.tex
	pdflatex writeup.tex

clean:
	rm -f *.aux *.log *.out *.bbl *.blg *.pdf
