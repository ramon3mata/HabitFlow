// Import Angular's component decorator
import { ChangeDetectorRef, Component } from '@angular/core';

// Import Angular's common directives
import { CommonModule } from '@angular/common';

// Import Angular routing utilities
import { Router, RouterModule } from '@angular/router';

// Import the authentication service
import { AuthService } from '../services/auth.service';


// Handles user login
@Component({
  selector: 'app-login',
  imports: [CommonModule, RouterModule],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {

  // Store the login response message
  response: string = '';

  constructor(
    private authService: AuthService,
    private router: Router,
    private changeDetector: ChangeDetectorRef
  ) {}

  refreshValidation() {
    this.changeDetector.markForCheck();
  }

  // Authenticate the user and navigate to the dashboard
  login(event: SubmitEvent, username: string, password: string) {
    event.preventDefault();

    // Ensure both fields contain a value
    if (!username.trim() || !password.trim()) {
      this.response = 'Please enter your username and password.';
      return;
    }

    // Send the login request to the backend
    this.authService.login({ username, password }).subscribe({

      // Save the authentication token and redirect on success
      next: (response) => {
        this.authService.setToken(response.token);
        this.response = 'Login successful';
        this.router.navigate(['/dashboard']);
      },

      // Display an error message if login fails
      error: () => {
        this.response = 'Invalid username or password';
        this.changeDetector.markForCheck();
      }

    });
  }
}
