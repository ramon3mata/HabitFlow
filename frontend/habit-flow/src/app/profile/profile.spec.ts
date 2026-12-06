import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { ProfileComponent } from './profile';

describe('ProfileComponent', () => {
  let fixture: ComponentFixture<ProfileComponent>;
  let http: HttpTestingController;

  const profile = { username: 'habit-user', email: 'user@example.test' };

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProfileComponent],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    TestBed.inject(AuthService).setToken('mock-profile-token');
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(ProfileComponent);
    await fixture.whenStable();

    const request = http.expectOne({ method: 'GET', url: '/api/users/profile/' });
    expect(request.request.headers.get('Authorization')).toBe('Token mock-profile-token');
    request.flush(profile);
    await fixture.whenStable();
  });

  afterEach(() => {
    localStorage.removeItem('token');
    http.verify();
  });

  it('loads the account fields from the profile response', () => {
    const email = fixture.nativeElement.querySelector('input[type="email"]') as HTMLInputElement;
    expect(email.value).toBe(profile.email);
  });

  it('renders the asynchronous update confirmation', async () => {
    const component = fixture.componentInstance;
    component.email = 'new@example.test';
    component.saveChanges();

    const request = http.expectOne({ method: 'PUT', url: '/api/users/profile/' });
    expect(request.request.body).toEqual({ username: profile.username, email: component.email });
    await fixture.whenStable();
    request.flush({ user: { ...profile, email: component.email } });
    await fixture.whenStable();
    expect(fixture.nativeElement.textContent).toContain('Profile updated successfully!');
  });
});
