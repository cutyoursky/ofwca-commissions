import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';
import { ApiService, komunikatBledu } from './api';
import { StawkaZapis } from './models';

const ZAPIS: StawkaZapis = {
  ofwcaId: 1,
  produktId: 2,
  typPolisy: null,
  czyAc: true,
  procent: 12.5,
  dataOd: '2026-01-01',
  dataDo: null,
  aneksRef: 'ANEKS',
};

describe('ApiService', () => {
  let api: ApiService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    api = TestBed.inject(ApiService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('towarzystwa: GET /api/towarzystwa', async () => {
    const wynik = firstValueFrom(api.towarzystwa());
    http.expectOne({ method: 'GET', url: '/api/towarzystwa' }).flush([
      { id: 1, nazwa: 'UNIQA', parserKey: 'uniqa_panel' },
    ]);
    expect(await wynik).toEqual([{ id: 1, nazwa: 'UNIQA', parserKey: 'uniqa_panel' }]);
  });

  it('produkty: bez filtra i z towarzystwoId', () => {
    api.produkty().subscribe();
    api.produkty(3).subscribe();
    http.expectOne('/api/produkty').flush([]);
    http.expectOne('/api/produkty?towarzystwoId=3').flush([]);
  });

  it('ofwca: GET /api/ofwca', () => {
    api.ofwca().subscribe();
    http.expectOne({ method: 'GET', url: '/api/ofwca' }).flush([]);
  });

  it('stawki: filtr tylko z podanych parametrow', () => {
    api.stawki().subscribe();
    api.stawki({ ofwcaId: 2 }).subscribe();
    api.stawki({ ofwcaId: 2, produktId: 5 }).subscribe();
    http.expectOne('/api/stawki').flush([]);
    http.expectOne('/api/stawki?ofwcaId=2').flush([]);
    http.expectOne('/api/stawki?ofwcaId=2&produktId=5').flush([]);
  });

  it('dodajStawke: POST /api/stawki z danymi', () => {
    api.dodajStawke(ZAPIS).subscribe();
    const req = http.expectOne({ method: 'POST', url: '/api/stawki' });
    expect(req.request.body).toEqual(ZAPIS);
    req.flush({ id: 1, ...ZAPIS });
  });

  it('zmienStawke: PUT /api/stawki/{id} z danymi', () => {
    api.zmienStawke(3, ZAPIS).subscribe();
    const req = http.expectOne({ method: 'PUT', url: '/api/stawki/3' });
    expect(req.request.body).toEqual(ZAPIS);
    req.flush({ id: 3, ...ZAPIS });
  });

  it('usunStawke: DELETE /api/stawki/{id}', () => {
    api.usunStawke(3).subscribe();
    http.expectOne({ method: 'DELETE', url: '/api/stawki/3' }).flush(null, {
      status: 204,
      statusText: 'No Content',
    });
  });

  it('importy: GET /api/importy', () => {
    api.importy().subscribe();
    http.expectOne({ method: 'GET', url: '/api/importy' }).flush([]);
  });

  it('importuj: POST multipart z plikiem i towarzystwoId', () => {
    const plik = new File(['abc'], 'raport.xlsx');
    api.importuj(plik, 7).subscribe();

    const req = http.expectOne({ method: 'POST', url: '/api/importy' });
    const dane = req.request.body as FormData;
    expect(dane.get('towarzystwoId')).toBe('7');
    expect((dane.get('plik') as File).name).toBe('raport.xlsx');
    req.flush({});
  });

  it('usunImport: DELETE /api/importy/{id}', () => {
    api.usunImport(4).subscribe();
    http.expectOne({ method: 'DELETE', url: '/api/importy/4' }).flush(null, {
      status: 204,
      statusText: 'No Content',
    });
  });

  it('transakcje: GET /api/importy/{id}/transakcje', () => {
    api.transakcje(4).subscribe();
    http.expectOne({ method: 'GET', url: '/api/importy/4/transakcje' }).flush([]);
  });

  it('doWyjasnienia: GET /api/do-wyjasnienia', () => {
    api.doWyjasnienia().subscribe();
    http.expectOne({ method: 'GET', url: '/api/do-wyjasnienia' }).flush([]);
  });

  it('zatwierdz: POST /api/podsumowanie/{okres}/zatwierdzenie', () => {
    api.zatwierdz('2026-08').subscribe();
    http.expectOne({ method: 'POST', url: '/api/podsumowanie/2026-08/zatwierdzenie' }).flush({});
  });

  it('cofnijZatwierdzenie: DELETE /api/podsumowanie/{okres}/zatwierdzenie', () => {
    api.cofnijZatwierdzenie('2026-08').subscribe();
    http
      .expectOne({ method: 'DELETE', url: '/api/podsumowanie/2026-08/zatwierdzenie' })
      .flush(null, { status: 204, statusText: 'No Content' });
  });

  it('podsumowanie: GET /api/podsumowanie/{okres}', () => {
    api.podsumowanie('2026-08').subscribe();
    http.expectOne({ method: 'GET', url: '/api/podsumowanie/2026-08' }).flush({});
  });
});

describe('komunikatBledu', () => {
  it('bierze detail z BladApi', () => {
    const blad = new HttpErrorResponse({ status: 409, error: { detail: 'Ten plik już był' } });
    expect(komunikatBledu(blad)).toBe('Ten plik już był');
  });

  it('lista bledow walidacji FastAPI -> pierwsze msg', () => {
    const blad = new HttpErrorResponse({
      status: 422,
      error: { detail: [{ msg: 'Field required' }, { msg: 'inne' }] },
    });
    expect(komunikatBledu(blad)).toBe('Field required');
  });

  it('brak polaczenia (status 0) -> komunikat o serwerze', () => {
    const blad = new HttpErrorResponse({ status: 0 });
    expect(komunikatBledu(blad)).toBe('Brak połączenia z serwerem API');
  });

  it('inny blad bez detail -> komunikat ze statusem', () => {
    const blad = new HttpErrorResponse({ status: 500 });
    expect(komunikatBledu(blad)).toBe('Błąd serwera (500)');
  });
});
