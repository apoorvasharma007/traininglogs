- The Supabase publishable key is a plain setting in Terraform instead of a stored secret: the app
  gives it to every visitor anyway. Prod and staging now store three secrets each, which together
  fit Google's 6 free a month.
