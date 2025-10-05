import trafilatura

url1 = 'https://wiadomosci.gazeta.pl/swiat/7,198075,32301685,wladimir-putin-odgraza-sie-stanom-zjednoczonym-mowi-o-nowym.html'
url = 'https://www.polsatnews.pl/wiadomosc/2025-10-05/burza-po-reformie-ministra-sprawiedliwosci-wyjatkowa-bezczelnosc/'
# Pobierz stronę
downloaded = trafilatura.fetch_url(url)

# Wyciągnij tekst
text = trafilatura.extract(downloaded)

# Z dodatkowymi metadanymi
metadata = trafilatura.extract(downloaded, include_comments=True,
                               output_format='json', with_metadata=True)

print(text)