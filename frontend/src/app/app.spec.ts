import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';
import { routes } from './app.routes';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter(routes)],
    }).compileComponents();
  });

  it('pokazuje nazwe aplikacji w pasku', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('mat-toolbar')?.textContent).toContain('OFWCA Prowizje');
  });

  it('ma linki do ekranow Import, Do wyjasnienia, Rozliczenie, Stawki', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const linki = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('nav a'),
    ).map((a) => [a.textContent?.trim(), a.getAttribute('href')]);
    expect(linki).toEqual([
      ['Import', '/import'],
      ['Do wyjaśnienia', '/do-wyjasnienia'],
      ['Rozliczenie', '/rozliczenie'],
      ['Stawki', '/stawki'],
    ]);
  });
});

describe('routes', () => {
  it('pusta sciezka przekierowuje na import', () => {
    expect(routes.find((r) => r.path === '')?.redirectTo).toBe('import');
  });
});
