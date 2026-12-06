import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Login } from './login';

describe('Login', () => {
  let fixture: ComponentFixture<Login>;
  let http: HttpTestingController;

  beforeEach(async () => {
    localStorage.removeItem('token');
    await TestBed.configureTestingModule({
      imports: [Login],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(Login);
    await fixture.whenStable();
  });

  afterEach(() => http.verify());

  function fill(name: string, value: string) {
    const input: HTMLInputElement = fixture.nativeElement.querySelector(`input[name="${name}"]`);
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
  }

  function submit() {
    fixture.nativeElement.querySelector('button[type="submit"]').click();
  }

  it('renders the login form', () => {
    expect(fixture.nativeElement.querySelector('h1')?.textContent).toBe('Login');
  });

  it('handles an empty submit without an API request', async () => {
    submit();
    await fixture.whenStable();

    http.expectNone('/api/users/login/');
    expect(fixture.nativeElement.textContent).toContain('Please enter your username and password.');
  });

  it('keeps input entered as soon as the login form renders', async () => {
    fixture.destroy();
    fixture = TestBed.createComponent(Login);
    fixture.detectChanges();
    fill('username', 'habit-user');
    fill('password', 'first-try');
    await fixture.whenStable();
    submit();

    const request = http.expectOne({ method: 'POST', url: '/api/users/login/' });
    expect(request.request.body).toEqual({ username: 'habit-user', password: 'first-try' });
    request.flush(null, { status: 401, statusText: 'Unauthorized' });
  });

  it('renders an asynchronous login error on the first submit', async () => {
    fill('username', 'habit-user');
    fill('password', 'wrong');
    await fixture.whenStable();
    submit();

    const request = http.expectOne({ method: 'POST', url: '/api/users/login/' });
    expect(request.request.body).toEqual({ username: 'habit-user', password: 'wrong' });
    await fixture.whenStable();
    request.flush({ error: 'Invalid credentials' }, { status: 401, statusText: 'Unauthorized' });
    await fixture.whenStable();

    expect(fixture.nativeElement.textContent).toContain('Invalid username or password');
    expect(localStorage.getItem('token')).toBeNull();
  });
});
